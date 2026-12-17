# 08 – Testing strategy

Most value sits in the domain, so most tests do too. No test may call a real LLM unless explicitly marked.

| Level | Tool | Scope | Notes |
|---|---|---|---|
| Domain | `pytest` | invariants I1–I7, every operation incl. edge cases (promotion, demotion, move clearing dependencies, cascade delete, cycles, origin check), kind/complete/status/progress/markers | Written **test-first** (TDD). Target ≥ 95 % line coverage of `planner.domain`. Prefer table-driven tests with small hand-written projects. |
| Application | `pytest` | services with in-memory fakes of every port: draft lifecycle, save conflict, discard keeps chat, chat retry loop (fake planner returning invalid then valid change sets) | Fakes live in `tests/fakes.py`. |
| Adapters – storage | `pytest` + `tmp_path` | round-trip project files, atomic write, index rebuild (missing / corrupt / stale), trash, unreadable file, schema version | |
| Adapters – LLM | `pytest` | provider factory; prompt assembly (contains project JSON, context, today's date, last 20 messages); parsing of the `respond` tool call into `PlannerReply` | Uses LangChain's fake chat models returning predefined tool calls. |
| Adapters – config | `pytest` | precedence CLI > env > file > default; masking; file mode 600 | |
| API | `pytest` + FastAPI `TestClient` | every endpoint's happy path and main errors (422 domain error, 409 conflict, 404) | Real JSON repository in `tmp_path`, fake planner. |
| Frontend logic | Vitest | layout function (main chain on central row, layers by longest path), i18n fallback, small view helpers | |
| End-to-end | Playwright | 4 flows against `planner --projects-dir <tmp> --provider fake`: (1) onboarding + create project via chat, (2) zoom into composite and back, (3) tick activity → composite turns green, progress updates, (4) save, reload page, state persists; discard reverts | The `fake` provider is test-only, enabled by `PLANNER_ENABLE_FAKE_PROVIDER=1`, and replays scripted replies. |
| Smoke (optional) | `pytest -m llm` | one real call per configured provider: reply parses and change set validates | Skipped automatically when the key/env is missing. Never in default runs. |

## Conventions

- Test names state the rule: `test_move_node_removes_dependencies_with_former_siblings`.
- One behaviour per test; arrange projects with a small builder (`tests/builders.py`).
- Bugs get a failing test before the fix.
