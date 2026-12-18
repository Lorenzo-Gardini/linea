# AGENTS.md

Linea (technical name `planner`): a local web app that turns a personal goal into a two-level DAG of SMART activities, edited through an LLM chat
and by hand, saved as JSON. Python 3.14 + FastAPI backend, React + TypeScript + React Flow frontend.

## Start here: the wiki

`docs/wiki/` is the source of truth for requirements, domain rules and decisions. Before any change:

1. Read `docs/wiki/index.md` (it explains how to use and update the wiki).
2. Read `docs/wiki/02-ubiquitous-language.md` and use its terms verbatim in code, UI strings and prompts.
3. Read the wiki page for the area you touch, and `docs/wiki/plan.md` for the current task.
4. Finish with `docs/wiki/07-definition-of-done.md`: update the wiki, add an ADR in `docs/wiki/adr/` for any decision
   that changes architecture, data format or domain rules, and tick the task in `plan.md`.

If code and wiki disagree, stop and resolve it: fix the code or update the wiki in the same change.

## Non-negotiables

- Domain rules live only in `src/planner/domain/` (pure, no I/O). The frontend renders what the API returns.
- Every plan change is a change set applied all-or-nothing; the LLM can never set completion.
- File writes are atomic; never delete user files (use `.trash/`).
- API keys never reach the browser, logs or project files.
- Every UI string goes in `frontend/src/i18n/en.json` and `it.json`.

## Commands

```bash
uv run planner                 # run the app (http://127.0.0.1:8765)
uv run pytest                  # backend tests (real LLM smoke tests: uv run pytest -m llm)
uv run ruff check && uv run ruff format --check && uv run mypy src
cd frontend && npm run dev     # frontend dev server (proxies /api)
cd frontend && npm test && npm run lint && npm run typecheck
cd frontend && npm run e2e     # Playwright against real servers with a scripted LLM (builds first)
cd frontend && npm run build   # outputs to src/planner/static (committed: users need no Node.js)
```

**Browser support** (N11): latest Chrome, Firefox and Safari. Baseline "newly available" web features are fine when all
three ship them; no polyfills. Check current patterns with the `modern-web-guidance` skill before frontend work.
