# Phase 5 – Functional Frontend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A working prototype: every use case UC1–UC15 usable in the browser on top of the phase 1–4 API, with functional (not final) styling.

**Architecture:** React SPA in `frontend/`, built by Vite into `src/planner/static` and served by FastAPI. The server is the source of truth: every mutation returns a `ProjectView` that replaces the client state; the frontend holds no domain rules (wiki 05). Presentation logic only: layout, zoom level, i18n, dialogs.

**Tech Stack (checked 2026-12-17):** React 19.3, `@xyflow/react` 13, Vite 8 + `@vitejs/plugin-react` 6, TypeScript (strict), Vitest 5 (pure logic), Playwright 1.66 (flows, real browser), ESLint 10 + typescript-eslint. No router, state or i18n library (ADR-0002).

**Spec:** `docs/wiki/11-user-interface.md` (primary), `docs/wiki/04-use-cases.md` (UC1–UC15 ACs), `docs/wiki/05-architecture.md` (REST API, view shape, errors), `docs/wiki/06-non-functional-requirements.md` (N9 accessibility, N10 i18n, N11 browsers), `docs/wiki/adr/0002-local-web-stack.md`, `docs/wiki/adr/0009-automatic-layout.md`.

## Global Constraints

- Every UI string in `frontend/src/i18n/en.json` and `it.json` (same keys, checked by a test); missing keys fall back to English; dates and relative times with `Intl` (N10). Terms from `docs/wiki/02-ubiquitous-language.md` verbatim.
- Every mutating request sends `X-Planner: 1`; errors arrive as `{"error": {code, message, op_index}}` and are shown with the translated `error.<code>` text when one exists, else the server message.
- Effort and status never by colour alone: label or icon always present; every action reachable by keyboard; `prefers-reduced-motion` makes the zoom instant (N9).
- Browsers (N11): latest Chrome, Firefox, Safari. Baseline "newly available" features are allowed when all three ship them; no polyfills. Do not rely on `closedby` (no Safari): Esc handling comes from native `showModal()`.
- Modern Web Guidance patterns adopted (consulted 2026-12-17):
  - Blocking confirmations and the conflict dialog: native `<dialog>` opened with `showModal()` from a ref; `aria-labelledby` on its `<h1>`; `autofocus` on the safe action (Cancel/Keep); `<form method="dialog">` buttons, `returnValue` read on `close` and reset to `''` (`''` = dismissed). No `role="dialog"`, `aria-modal`, focus trap or Esc handler. CSS: `dialog:modal { overscroll-behavior: contain }`, `dialog::backdrop { overflow: hidden; overscroll-behavior: contain }`; never `display` on bare `dialog`.
  - Node card: a non-modal `<dialog>` opened with `show()` (the user keeps working on the graph), visible close button, `aria-labelledby`.
  - Menus (home card "⋯", "Move to…"): a `popover` element with buttons, toggled by `popovertarget`.
  - Forms: native constraint validation (`required`, `type`, `pattern`), errors styled with `:user-invalid` and announced by syncing `aria-invalid` + `aria-describedby`, hints above inputs.
  - Zoom into a composite: `document.startViewTransition` with one shared `view-transition-name` on the zoomed node / level container, removed afterwards; skipped when unsupported or under reduced motion; focus moved to the breadcrumb's current item after the transition.
  - Theme: `<meta name="color-scheme" content="light dark">`, `:root { color-scheme: light dark }`, tokens with `light-dark()`; progress shown with native `<progress>` styled with `accent-color`.
- `PUT /api/settings` sends only fields the user changed; fields whose source is `cli` or `env` are read-only (UC12 AC3, closes the phase 3 open point).
- The built SPA in `src/planner/static` is committed (ADR-0002: users need no Node.js); rebuilt in Task 8.
- Commands: `cd frontend && npm test` (Vitest), `npm run lint`, `npm run typecheck`, `npm run build`, `npm run e2e` (Playwright, builds first). One branch per task, rebase, ff-merge; deferred findings go to `plan.md` § Open points.

## Review Focus

- Two quick edits in a row (tick, then rename) while the first request is in flight: the second response must not be overwritten by the first (responses applied in request order; the last response wins) → test in Task 1 (`api/store` ordering).
- A 422 domain error from a manual edit (e.g. a cycle) shows a readable message and leaves the graph unchanged → e2e in Task 5.
- Reload the page on `/projects/<id>` (or open it directly): the SPA route loads, and the unsaved draft is still there (it lives on the server) → e2e in Task 6.
- Italian browser with no language in settings: the UI is Italian; switching to English in settings applies without reload → Vitest + e2e in Task 2.
- A composite whose children are all hidden at its level (zoomed out) still shows its progress; zooming into an empty composite shows the "+" affordance, not a blank canvas → e2e in Task 4.

---

## File structure

```
frontend/
  package.json, vite.config.ts, tsconfig.json, eslint.config.js, playwright.config.ts, index.html
  src/main.tsx, src/App.tsx                    # providers + route switch
  src/api/types.ts                             # TS mirror of the API (views, operations, settings, errors)
  src/api/client.ts                            # fetch wrapper: X-Planner, ApiError
  src/api/store.ts                             # useProject(id): view state, ordered mutations
  src/router.ts                                # History API routes: /, /projects/:id, /settings, /onboarding
  src/i18n/en.json, it.json, i18n.tsx          # I18nProvider, useT(), pickLanguage()
  src/ui/ConfirmDialog.tsx, Menu.tsx, ProgressBar.tsx, EffortBadge.tsx, StatusIcon.tsx, relativeTime.ts
  src/styles/tokens.css, base.css
  src/features/onboarding/, settings/, home/, project/ (Header, Breadcrumb, Graph, NodeCard, ChatPanel)
  src/layout/layout.ts                         # pure layered layout (ADR-0009)
  e2e/*.spec.ts, e2e/serve.mjs, e2e/llm-script.json
src/planner/static/                            # build output (committed in Task 8)
```

---

### Task 1: Skeleton, API client, store, i18n, router

**Interfaces (produced):**
- `api/types.ts`: `Progress {done,total,percent}`; `Effort = 'low'|'medium'|'high'`; `Timing = {kind:'none'} | {kind:'deadline', date:string} | {kind:'cadence', text:string}`; `PlanNode {id, parent_id: string|null, title, description, done_when, relevance, effort, timing, depends_on: string[], completed}`; `ChatMessage {role:'user'|'assistant', content, created_at}`; `Project {id,title,goal,context,nodes,next_node_seq,revision,created_at,updated_at,chat}`; `NodeView {kind:'activity'|'composite', status:'ready'|'waiting'|'completed', progress, marker: 'added'|'modified'|'deleted'|null}`; `ProjectView {project, progress, ready_count, nodes: Record<string,NodeView>, ghosts: PlanNode[], dirty, base_revision}`; `ProjectSummary`, `SourcedView {value: string|null, source:'cli'|'env'|'file'|'default'}`, `SettingsView`, `FolderCheck`, `ChatResult {view, reply, summary:{added,modified,deleted}}`; `Operation` union of the 8 ops (wiki 03).
- `api/client.ts`: `class ApiError extends Error {status, code, opIndex: number|null, extra}`; `api.get<T>(path)`, `api.post<T>(path, body?, {signal}?)`, `api.put<T>`, `api.del(path)` — prefix `/api`, JSON, `X-Planner: 1` on non-GET.
- `api/store.ts`: `useProject(id): {view, error, busy, apply(ops: Operation[]): Promise<boolean>, save(force?), discard(), chat(message, signal), reload()}`; mutations are queued so they reach the server in order; each response replaces `view`; an `ApiError` sets `error` (cleared by the next success) and returns `false`.
- `i18n.tsx`: `pickLanguage(setting: string|null, navigatorLanguages: readonly string[]): 'en'|'it'`; `translate(lang, key, params?)` with `{name}` interpolation and fallback to `en`, then to the key; `I18nProvider {language}`, `useT(): (key, params?) => string`, `useLanguage()`.
- `router.ts`: `type Route = {name:'home'} | {name:'project', id:string} | {name:'settings'} | {name:'onboarding'} | {name:'not_found'}`; `parseRoute(pathname): Route`; `navigate(path)`; `useRoute(): Route` (`useSyncExternalStore` on `popstate` + custom event); `setLeaveGuard(fn: (() => Promise<boolean>) | null)` consulted by `navigate` (used in Task 6).
- Vite: dev proxy `/api` → `http://127.0.0.1:8765`; `build.outDir = '../src/planner/static'`, `emptyOutDir: true`.

**Tests (Vitest):** `i18n.test.ts`: `en.json` and `it.json` have identical key sets; fallback to English for a key missing in `it`; interpolation; `pickLanguage(null, ['it-IT'])` → `it`, `(null, ['de'])` → `en`, `('en', ['it'])` → `en`. `client.test.ts` (stub `fetch`): POST sends `X-Planner: 1` and JSON; GET does not need it; a `{"error":…}` 422 throws `ApiError` with `code`, `opIndex`. `store.test.ts`: two `apply` calls with the first response delayed → requests sent in order, final `view` is the second response. `router.test.ts`: `parseRoute` for the four routes and an unknown path.

- [ ] `npm create`-free manual scaffold; install deps; RED tests → implement → GREEN; `npm run lint && npm run typecheck && npm test && npm run build` (build creates `src/planner/static/index.html`; `.gitignore` it until Task 8). Commit `feat(frontend): skeleton, API client, store, i18n, router`.

---

### Task 2: Onboarding and settings (UC1, UC12, UC13, UC15)

- Onboarding (route chosen by `App` when `settings.needs_onboarding`): folder field prefilled `~/Documents/Planner`; "Check" → `POST /settings/validate-folder`; when missing, a "Create folder" action (`create: true`); non-writable → error; "Continue" → `PUT /settings {projects_dir}` → optional LLM step (provider, model, key; "Skip") → home.
- Settings page: projects folder (same validation), language (`en`/`it`; applies immediately), provider select, model, base URL (only for `local`), one masked key field per provider (placeholder shows the masked value; empty means unchanged), "Test connection" → `POST /settings/test-llm` showing `reply` or `error`. Values with source `cli`/`env` are disabled with a "set by <source>" note. Save sends only changed fields.
- **E2E first** (`e2e/onboarding.spec.ts`, server without a folder): onboarding appears; a new folder path offers creation; after Continue the home shows. `e2e/settings.spec.ts`: switch language to Italiano → header text changes without reload; a key field shows the masked value and its full value never appears in the page; Test connection with the scripted model reports success.
- [ ] Commit `feat(frontend): onboarding and settings`.

---

### Task 3: Home grid (UC2, UC11)

- Cards newest first (API order); first card "New project" (`POST /projects` with the translated default title → navigate to the project, chat focused); each card: title, goal excerpt, `<progress>` with "2/12 · 21 %", ready count, relative last-modified (`Intl.RelativeTimeFormat`, helper `relativeTime(date, now, lang)` unit-tested), "⋯" menu with Delete → confirm dialog → `DELETE`. Unreadable projects show their error and only Delete.
- **E2E first** (`e2e/home.spec.ts`): empty folder shows only "New project"; after creating and saving a project it appears with "0/0"; delete asks confirmation and removes the card. Vitest: `relativeTime`.
- [ ] Commit `feat(frontend): home grid`.

---

### Task 4: Layout and project graph (UC5)

**Interfaces (produced):** `layout/layout.ts`: `layoutLevel(nodes: {id, depends_on: string[]}[]): Map<string, {column: number, row: number}>` — column = longest-path depth from the level's sources; main chain = the longest path (ties: smaller id, comparing the numeric part) on row 0; other nodes alternate rows −1, +1, −2, +2… in column order, choosing the free row nearest their first predecessor's row; deterministic. Pixel positions = `column * 280`, `row * 140` (constants in the module).

- Project view: header (← Home, title, project fraction · percent), breadcrumb `Project › <composite>` (Esc or the breadcrumb zooms out), React Flow canvas with custom node component: title; activities show `EffortBadge` (dot **and** label) and `StatusIcon` (completed ✓ / ready / waiting, icon + accessible label); composites show fraction · percent and a "zoom in" button; complete composites green. Edges from `depends_on` (dependencies only within the level). Level shown = children of the zoomed composite (or roots). Click composite → zoom with view transition; click activity → opens card (Task 5; until then a no-op). Empty level shows a centred "+" placeholder.
- Keyboard: nodes focusable in layout order (column, then row); Enter opens/zooms.
- **Tests first:** `layout.test.ts`: chain a→b→c on row 0 in columns 0,1,2; a parallel b′ (a→b′→c) goes to row −1 in column 1; ties broken by id (`n2` before `n10`); a node with no deps and no dependants goes to column 0, off the main row; deterministic for shuffled input. `e2e/project.spec.ts`: a project created through the API with 2 phases (one composite with 2 children) shows 2 nodes at the top level; clicking the composite shows its children and the breadcrumb; Esc returns; header shows the fraction.
- [ ] Commit `feat(frontend): layout and project graph`.

---

### Task 5: Node card and manual graph editing (UC6, UC7, UC8)

- Card (non-modal dialog, right side): title, description, done-when (with "not verifiable yet" hint when empty), relevance, effort (radio group as traffic light with labels), timing editor (none / deadline date input / cadence text); edits sent as one `update_node` on blur/change (only changed fields). Activities: completion checkbox → `set_completed`; ticking a `waiting` activity shows a non-blocking notice. Composites: progress instead of the checkbox, "Details" opens the card. Actions: "Split into sub-activities" (adds a child `n<next_node_seq>` to the activity, zooms in), "Move to…" (popover listing top level and composites other than its own parent → `move_node`), "Delete" (composite: confirm dialog; completed activity: warning dialog) → `delete_node`.
- Graph: "+" adds `n<next_node_seq>` titled with the translated "New activity" in the current level and opens its card; connecting handles → `add_dependency` (target depends on source); selecting an edge or node + Delete/Backspace → `remove_dependency` / delete flow; Space toggles completion of the focused activity. Domain errors show as an inline alert with the translated `error.<code>`.
- **E2E first** (`e2e/editing.spec.ts`): add two activities by hand, connect them, try to connect back → cycle message, graph unchanged; edit done-when and effort in the card → node shows the new effort label; tick an activity → composite turns complete when all children are done; split an activity → it becomes a composite with one child; delete a composite asks confirmation.
- [ ] Commit `feat(frontend): node card and manual editing`.

---

### Task 6: Draft UX (UC9, UC10)

- Markers: `added`/`modified` badge + accent border on nodes; `ghosts` of the current level rendered as dashed, non-interactive nodes. Header: "● unsaved" when `dirty`; Save (button and Cmd/Ctrl+S) and Discard (confirm dialog; `{"abandoned": true}` → home). Save 409 `revision_conflict` → conflict dialog: "Overwrite" (`save(force=true)`) or "Reload" (discard, then reload) or Cancel.
- Leave guard: `setLeaveGuard` while `dirty` → navigating home asks "Save / Discard / Cancel" in a dialog; `beforeunload` (`preventDefault`) while `dirty`.
- **E2E first** (`e2e/draft.spec.ts`): edit → unsaved indicator and `added` badge; Ctrl+S → indicator and badges gone; reload the page with unsaved changes → draft still there (server-side), via `page.reload()` after accepting `beforeunload`; Discard reverts and keeps the chat; a never-saved project discarded returns home; conflict: change the file on disk (rewrite it via the repository JSON in the test's projects folder with a higher revision), Save → conflict dialog → Overwrite succeeds; back to home with unsaved changes asks confirmation.
- [ ] Commit `feat(frontend): draft markers, save, discard, conflicts, leave guard`.

---

### Task 7: Chat panel and cancellation (UC3, UC4)

- Backend: `POST /projects/{id}/chat` runs `ChatService.send` as a task and cancels it when the client disconnects (`await request.is_disconnected()` polled every 0.5 s while waiting). Cancellation during the model call leaves the user message in the chat and no operations applied. **Test first** (`tests/application/test_chat_service.py::test_cancelled_send_keeps_message_and_plan`): a planner whose `respond` awaits forever; cancel the `send` task → draft has the user message, nodes unchanged.
- Frontend: collapsible right panel; message list (user/assistant), textarea (Enter sends, Shift+Enter newline), "thinking" state with Cancel (`AbortController`), the summary line "+3 added · 2 modified · 1 deleted" under the assistant reply (only when non-zero), errors (`llm_not_configured` with a link to settings, `llm_invalid`, `llm_error`) shown inline; the panel focuses the textarea on a new project (UC3 AC1).
- E2E harness change: `ScriptedChatModel` is created once per app when `PLANNER_FAKE_LLM` is set (closes the phase 4 open point), so a script spans several requests. **Test first:** `tests/adapters/test_api_chat.py::test_fake_llm_script_spans_requests`.
- **E2E first** (`e2e/chat.spec.ts`, scripted model): a new project → the chat is focused; first reply asks a question (no operations); second reply builds a two-phase plan → nodes appear with `added` badges and the summary "+5 added"; an invalid scripted change set three times → error message, plan unchanged.
- [ ] Commit `feat(chat): chat panel with cancellation`.

---

### Task 8: End-to-end gate, build, docs

- The four wiki 08 flows as one spec (`e2e/flows.spec.ts`): (1) onboarding + create a project via chat, (2) zoom into a composite and back, (3) tick activities → composite turns green, progress updates, (4) save, reload, state persists; discard reverts.
- `npm run build` into `src/planner/static`, remove the `.gitignore` entry, commit the build; `uv run planner --no-browser` smoke: `/` serves the SPA, `/projects/<id>` deep link serves `index.html`.
- AGENTS.md: browser-support policy line (N11 + "no polyfills"); commands for `npm run e2e`. Wiki 08 (Playwright harness: `e2e/serve.mjs`, ports, scripted model), wiki 11 (patterns adopted from Modern Web Guidance), plan.md: tick phase 5, close the open points fixed here, add any deferred ones.
- Gate: backend `uv run pytest && uv run ruff check && uv run ruff format --check && uv run mypy src`; frontend `npm run lint && npm run typecheck && npm test && npm run e2e`.
- [ ] Commit `test(e2e): wiki flows; build: commit static SPA; docs`.
