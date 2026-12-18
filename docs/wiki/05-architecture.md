# 05 – Architecture

Hexagonal (ports and adapters) around a pure domain. Decisions: [ADR-0002](adr/0002-local-web-stack.md) (stack),
[ADR-0003](adr/0003-hexagonal-architecture.md) (layers), [ADR-0005](adr/0005-server-side-draft.md) (draft).

```mermaid
flowchart LR
  subgraph Browser
    UI[React SPA<br/>React Flow graph]
  end
  subgraph Python process  - uv run planner
    API[Web adapter<br/>FastAPI routes]
    APP[Application services<br/>ProjectService · ChatService · SettingsService]
    DOM[Domain<br/>Project · Node · operations · progress]
    DS[(DraftStore<br/>in-memory)]
    REPO[ProjectRepository<br/>JSON files]
    LLM[LLMPlanner<br/>LangChain]
    TOOLS[ToolRegistry<br/>empty in v1]
    CFG[SettingsStore<br/>settings.json + env + CLI]
  end
  UI -- JSON over HTTP --> API --> APP --> DOM
  APP --> DS
  APP --> REPO
  APP --> LLM --> TOOLS
  APP --> CFG
  LLM -. HTTPS .-> Providers[(Anthropic · Google · xAI · OpenAI · local server)]
```

## Rules

- **Domain** imports nothing from the other layers and does no I/O. All rules in [03](03-domain-model.md) live here.
- **Application** orchestrates use cases and depends only on the domain and on **ports** (Python `Protocol`s).
- **Adapters** implement ports (JSON storage, LangChain, settings) or drive the application (FastAPI, CLI).
- The frontend contains **no domain rules**: statuses, progress, markers and validation come from the API. It owns only presentation logic (layout, zoom, i18n). It may hide a control the server would refuse ("Split" only on top-level activities, "Move to…" targets limited to the two levels); the server still validates every change.

## Source layout

```
pyproject.toml                  # uv project; console script `planner = planner.cli:main`
src/planner/
  domain/
    model.py                    # Project, Node, Timing, Effort, ChatMessage
    operations.py               # Operation types, ChangeSet, apply_change_set()
    derived.py                  # kind, is_complete, status, progress, change markers
    errors.py                   # DomainError(code, message, op_index)
  application/
    ports.py                    # ProjectRepository, DraftStore, LLMPlanner, ToolRegistry, SettingsStore
    projects.py                 # ProjectService
    chat.py                     # ChatService
    settings.py                 # SettingsService
    views.py                    # ProjectView: project + derived values for the API
  adapters/
    storage_json/               # JsonProjectRepository (files + index cache + trash)
    drafts_memory.py            # InMemoryDraftStore
    llm_langchain/              # LangChainPlanner, provider factory, prompts/
    config/                     # file/env/CLI settings resolution
    web/                        # FastAPI app, routes, static files
  cli.py                        # argument parsing, starts uvicorn, opens browser
  static/                       # built frontend (output of `npm run build`)
frontend/
  src/
    api/                        # typed client for the REST API
    features/home, project, graph, card, chat, settings, onboarding/
    layout/                     # pure layered-layout function (main chain centred)
    i18n/en.json, it.json
tests/
  domain/ application/ adapters/ e2e/
docs/wiki/
```

## Ports

```python
class ProjectRepository(Protocol):
    def list_summaries(self) -> list[ProjectSummary]: ...          # from index, rebuilt if stale
    def get(self, project_id: UUID) -> Project | None: ...
    def save(self, project: Project, expected_revision: int | None) -> Project: ...  # raises RevisionConflict
    def trash(self, project_id: UUID) -> None: ...

class DraftStore(Protocol):
    def get(self, project_id: UUID) -> Draft | None: ...
    def put(self, draft: Draft) -> None: ...
    def drop(self, project_id: UUID) -> None: ...

class LLMPlanner(Protocol):
    async def respond(self, project: Project, history: list[ChatMessage],
                      user_message: str) -> PlannerReply: ...         # message + ChangeSet (unvalidated)

class ToolRegistry(Protocol):
    def tools(self) -> list[PlannerTool]: ...                       # v1: empty

class SettingsStore(Protocol):
    def load(self) -> ResolvedSettings: ...                         # values + their source (cli|env|file|default)
    def save(self, settings: Settings) -> None: ...                 # file only
```

A future SQL/NoSQL back-end is a new `ProjectRepository` adapter; nothing else changes.
A future LLM tool is a new `PlannerTool` registered in the `ToolRegistry` ([09](09-llm-integration.md)).

## REST API (`/api`, JSON)

| Method & path | Purpose |
|---|---|
| `GET /settings` | Resolved settings (keys masked, each value with its source). |
| `PUT /settings` | Update settings file (projects folder, language, provider, model, base URL, keys). |
| `POST /settings/test-llm` | Minimal request to the active provider. |
| `POST /settings/validate-folder` | Check/create a folder path. |
| `GET /projects` | Project summaries for the home. |
| `POST /projects` | Create a new project draft (not on disk yet); returns its view. |
| `GET /projects/{id}` | Project view: draft if one exists, else saved version; includes derived kind, status, progress, markers, `dirty`. |
| `POST /projects/{id}/changes` | Apply a user change set to the draft (origin `user`). 422 with domain error on failure. |
| `POST /projects/{id}/chat` | Send a user message; runs the LLM; returns assistant message, change summary and new view. |
| `POST /projects/{id}/save` | Body `{force: bool}`. 409 on revision conflict unless forced. |
| `POST /projects/{id}/discard` | Revert plan to saved version (chat kept). |
| `DELETE /projects/{id}` | Move to trash. |

Bodies: `POST /projects {"title"}` (the UI sends the translated "New project"; returns 201 and the view);
`POST /projects/{id}/changes {"operations": [...]}`; `POST /projects/{id}/save {"force": false}` (body optional);
`POST /settings/validate-folder {"path", "create": false}` → `{path, exists, writable, created}`;
`POST /projects/{id}/chat {"message"}` (non-empty) → `{view, reply, summary: {added, modified, deleted}}`; if the client
closes the request while the model is thinking (the UI's Cancel), the server stops waiting, applies nothing, keeps the user
message and answers 499; the summary
counting this change set only; `POST /settings/test-llm` (no body) → always 200, `{"ok": true, "reply"}` (first 200
characters) or `{"ok": false, "error"}` (key-free);
`PUT /settings` takes only the fields to change (`projects_dir`, `language`, `provider`, `model`, `base_url`,
`api_keys: {provider: key | null}`; a key containing `…` is the masked echo and is ignored); a new `projects_dir`
must exist and be writable, and changing it drops every open draft. `discard` returns the view, or
`{"abandoned": true}` for a never-saved project. `DELETE` returns 204.

The project view is `{project, progress, ready_count, nodes: {id: {kind, status, progress, marker}}, ghosts, dirty,
base_revision}`; `ghosts` are the saved nodes shown as deleted.

Errors are `{"error": {"code", "message", "op_index"}}`: domain errors and `invalid_value` 422 (with `op_index`),
`invalid_request` 422 (never echoes input), `unreadable` 422, `invalid_folder` 422, `not_found` 404,
`internal` 500 (any unexpected error: logged with its traceback, nothing echoed), `revision_conflict` 409 (adds `expected`, `actual`), `no_projects_dir` 409, `llm_not_configured` 409, `folder_changed` 409 (the projects folder changed while the assistant was thinking: the reply is dropped with its draft), `llm_invalid` 422
(change set still invalid after the retries), `llm_error` 502 (provider failure or timeout, key-free), `forbidden` 403, `settings_error` 500,
other HTTP errors `http_<status>` (e.g. `http_405`). A foreign Host header is refused by the middleware with a plain-text
400 before any route runs. A projects folder must be an absolute path (after `~` expansion).

Every `/api` request other than GET/HEAD must send the header `X-Planner: 1`, and only localhost Host headers are
accepted ([ADR-0010](adr/0010-concurrency-and-local-security.md)). No OpenAPI/Swagger page is served (it would load assets from a CDN, against N3).

Everything else serves the SPA from `src/planner/static` (unknown paths return `index.html`; without a build, a
placeholder page).

## Chat data flow

1. `ChatService` loads the draft (creating it from the saved version if needed) and appends the user message.
2. Calls `LLMPlanner.respond(project, last_20_messages, message)`.
3. Applies the reply's change set with origin `llm` on a copy. On `DomainError`, re-asks the LLM with the error (max 2 retries).
4. On success stores the new draft, appends the assistant message, returns the view and a change summary.
5. On final failure appends nothing to the plan, returns a readable error; the user message stays in the chat.

## Draft storage

When the resolved projects folder changes (through `PUT /settings` or by editing `settings.json` by hand while the
server runs), every open draft is dropped before the next request is served: a draft is never saved into a folder it was
not opened from.

Drafts live in memory in the server process ([ADR-0005](adr/0005-server-side-draft.md)). A server restart loses unsaved drafts;
the browser warns before closing a tab with unsaved changes. Requests are handled one at a time in a single event loop
([ADR-0010](adr/0010-concurrency-and-local-security.md)), so no locking is needed beyond the revision check.
