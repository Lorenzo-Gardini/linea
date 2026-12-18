# AGENTS.md

Linea (technical name `planner`): a local web app that turns a personal goal into a two-level DAG of SMART
activities, edited through an LLM chat and by hand, saved as JSON. Python 3.14 + FastAPI backend, React + TypeScript +
React Flow frontend. User-facing overview: [README.md](README.md).

## Start here: the wiki

`docs/wiki/` is the source of truth for requirements, domain rules and decisions. Before any change:

1. Read `docs/wiki/index.md` (it explains how to use and update the wiki).
2. Read `docs/wiki/02-ubiquitous-language.md` and use its terms verbatim in code, UI strings and prompts.
3. Read the wiki page for the area you touch, and `docs/wiki/plan.md` for the current task and its open points.
4. Finish with `docs/wiki/07-definition-of-done.md`: update the wiki, add an ADR in `docs/wiki/adr/` for any decision
   that changes architecture, data format or domain rules, and tick the task in `plan.md`.

If code and wiki disagree, stop and resolve it: fix the code or update the wiki in the same change.

For anything visual, also read `PRODUCT.md` (users, purpose, name) and `DESIGN.md` (the "Transit Line Diagram"
world: tokens, components, rules). Use tokens only, keep signal yellow for "you are here", and never convey effort
or status by colour alone.

## Where things are

| Path | What |
| --- | --- |
| `src/planner/domain/` | model, invariants, operations (change sets), derived status and progress: pure, no I/O |
| `src/planner/application/` | use cases (`ProjectService`, `ChatService`), ports, settings resolution, views |
| `src/planner/adapters/` | JSON storage, settings file, in-memory drafts, LangChain planner, FastAPI app |
| `src/planner/cli.py` | the `planner` command |
| `src/planner/static/` | the built frontend (committed, served by FastAPI) |
| `frontend/src/` | React app: `api/` (client, store), `features/`, `ui/`, `layout/`, `i18n/`, `styles/` |
| `frontend/e2e/` | Playwright specs; `serve.mjs` starts real servers with a scripted LLM |
| `frontend/docs-shots/` | regenerates the README screenshots |
| `tests/` | backend tests, mirroring `src/planner/` |
| `docs/wiki/`, `docs/plans/` | specification and the implementation plans of each phase |

## Non-negotiables

- Domain rules live only in `src/planner/domain/` (pure, no I/O). The frontend renders what the API returns.
- Every plan change is a change set applied all-or-nothing; the LLM can never set completion.
- File writes are atomic; never delete user files (use `.trash/`).
- API keys never reach the browser, logs or project files. Tests never use real keys (`PLANNER_FAKE_LLM` scripts).
- Every UI string goes in `frontend/src/i18n/en.json` and `it.json`.

## How work is done here

- A phase starts with a plan in `docs/plans/` (tasks with interfaces and test names), then is executed test-first.
- One git branch per task, rebased onto `main` and merged fast-forward; commit messages follow `type(scope): summary`.
- Review findings that are not fixed go in `docs/wiki/plan.md` § Open points, never only in a chat or scratch file.
- After a frontend change: `npm run build` and commit `src/planner/static`; if the UI changed visibly, regenerate the
  README screenshots.

## Commands

```bash
uv run planner                 # run the app (http://127.0.0.1:8765)
uv run pytest                  # backend tests (real LLM smoke tests: uv run pytest -m llm)
uv run ruff check && uv run ruff format --check && uv run mypy src
cd frontend && npm run dev     # frontend dev server (proxies /api)
cd frontend && npm test && npm run lint && npm run typecheck
cd frontend && npm run e2e     # Playwright against real servers with a scripted LLM (builds first)
cd frontend && npm run build   # outputs to src/planner/static (committed: users need no Node.js)
cd frontend && npx playwright test -c playwright.docs.config.ts   # README screenshots (after a build)
```

**Browser support** (N11): latest Chrome, Firefox and Safari. Baseline "newly available" web features are fine when all
three ship them; no polyfills. Check current patterns with the `modern-web-guidance` skill before frontend work.
