# ADR-0002 – Local web application stack

- **Status:** Accepted · 2026-12-17

## Context
Single user, local data, one-command launch (`uv run planner`), Python 3.14, Streamlit excluded. An interactive zoomable graph is the core of the UI.

## Decision
- Backend: Python 3.14, FastAPI + Uvicorn, Pydantic v2, managed with `uv`; console script `planner`.
- Frontend: React + TypeScript + Vite; graph with React Flow (`@xyflow/react`); custom layered layout function.
- The built SPA is served by FastAPI from `src/planner/static`, so users need no Node.js.
- i18n with a minimal in-house `t()` over JSON dictionaries (no library needed for two languages).

## Alternatives
- Desktop app (Tauri, pywebview): native folder picker, but packaging cost now; the separate SPA keeps this open.
- Server-rendered HTML (HTMX): simpler build, but a rich interactive graph needs a JS graph library anyway.
- Svelte/Vue: viable; React chosen for React Flow, the most mature node-graph library.

## Consequences
Two toolchains in development (uv, npm). The build output must be refreshed before release.
