# 08 – Testing strategy

Most value sits in the domain, so most tests do too. No test may call a real LLM unless explicitly marked.

| Level | Tool | Scope | Notes |
|---|---|---|---|
| Domain | `pytest` | invariants I1–I7, every operation incl. edge cases (promotion, demotion, move clearing dependencies, cascade delete, cycles, origin check), kind/complete/status/progress/markers | Written **test-first** (TDD). Target ≥ 95 % line coverage of `planner.domain`. Prefer table-driven tests with small hand-written projects. |
| Application | `pytest` | services with in-memory fakes of every port: draft lifecycle, save conflict, discard keeps chat, `ChatService` (stub planner; user tick during thinking is kept) | Real JSON repository in `tmp_path`, in-memory drafts. |
| Adapters – storage | `pytest` + `tmp_path` | round-trip project files, atomic write, index rebuild (missing / corrupt / stale), trash, unreadable file, schema version | |
| Adapters – LLM | `pytest` | provider factory; prompt assembly (contains project JSON, context, today's date, last 20 messages); portable `respond` schema; the loop (retries with error feedback, plain-text fallback, tool rounds, timeout, key scrubbing) | `ScriptedChatModel` (`adapters/llm_langchain/scripted.py`) replays predefined tool calls and records what it received. Real providers: `uv run pytest -m llm`, opt-in, each skipped without its key (`PLANNER_SMOKE_<PROVIDER>_MODEL`, `PLANNER_SMOKE_LOCAL_URL`). |
| Adapters – config | `pytest` | precedence CLI > env > file > default; masking; file mode 600 | |
| API | `pytest` + FastAPI `TestClient` | every endpoint's happy path and main errors (422 domain error, 409 conflict, 404) | Real JSON repository in `tmp_path`, `ScriptedChatModel` injected via `create_app(model_factory=…)`. |
| Frontend logic | Vitest (`cd frontend && npm test`) | layout function (main chain on central row, layers by longest path), i18n fallback and key parity, API client, ordered store mutations, router, relative times | Pure functions; `fetch` stubbed. |
| End-to-end | Playwright (`cd frontend && npm run e2e`, builds first) | the 4 wiki flows in `e2e/flows.spec.ts`: (1) onboarding + create project via chat, (2) zoom into composite and back, (3) tick activity → composite turns green, progress updates, (4) save, reload page, state persists; discard reverts. Plus one spec per screen (onboarding, settings, home, project, editing, draft, chat). | `e2e/serve.mjs <port> <fresh\|ready> [script]` starts a real `planner` with temporary settings and folders, no `PLANNER_*` or `*_API_KEY` variables from the shell, and `PLANNER_FAKE_LLM=<script>`. Browsers: Chromium for every spec; Firefox and WebKit for the specs of the 8802 server (N11). Four servers: 8801 fresh (onboarding), 8802 ready (most specs, `llm-ping.json`), 8803 chat (`llm-chat.json`, consumed in order), 8804 fresh flows (`llm-flows.json`). Scripted replies may set `delay_seconds` to test the thinking state and Cancel. |
| Smoke (optional) | `pytest -m llm` | one real call per configured provider: reply parses and change set validates | Skipped automatically when the key/env is missing. Never in default runs. |

## Conventions

- Test names state the rule: `test_move_node_removes_dependencies_with_former_siblings`.
- One behaviour per test; arrange projects with a small builder (`tests/builders.py`).
- Bugs get a failing test before the fix.
