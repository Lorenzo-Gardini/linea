# Phase 3 – Application and API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Draft lifecycle and project use cases as application services, exposed through a local REST API that also serves the SPA, started by `uv run planner`.

**Architecture:** `ProjectService` orchestrates domain + `ProjectRepository` + `DraftStore` (ADR-0005). The FastAPI adapter builds a repository per request from the resolved settings, so changing the projects folder takes effect immediately; drafts are process-wide and cleared when the folder changes. All routes are `async def` and the app runs in one event loop, so requests never run in parallel threads: saves are serialized without locks (new ADR-0010). Local-only hardening: trusted Host header and a custom header on state-changing requests (blocks DNS rebinding and cross-site requests from web pages).

**Tech Stack:** FastAPI, Uvicorn, Starlette `TrustedHostMiddleware`, httpx (`TestClient`, dev only).

**Spec:** `docs/wiki/05-architecture.md` (REST API, Draft storage), `docs/wiki/03-domain-model.md` (Draft lifecycle, change markers), `docs/wiki/04-use-cases.md` (UC1, UC2, UC3 AC1/AC6/AC7, UC5–UC11, UC13, UC14), `docs/wiki/06-non-functional-requirements.md` (N2, N3, N4, N7), `docs/wiki/adr/0005-server-side-draft.md`.

## Global Constraints

- Runtime deps added: `fastapi`, `uvicorn`. Dev dep added: `httpx`.
- Errors are JSON `{"error": {"code": str, "message": str, "op_index": int | null}}`; HTTP status: domain error 422, `unreadable` 422, not found 404, `revision_conflict` 409 (body adds `expected`, `actual`), `no_projects_dir` 409, `invalid_folder` 422, `settings_error` 500.
- API keys never appear in any response (masked via `mask_key`) or log line.
- Every `/api` request with a method other than GET/HEAD must carry header `X-Planner: 1`, otherwise 403 `{"error": {"code": "forbidden", …}}`. The custom header forces a CORS preflight, which the server never approves, so web pages cannot call the API.
- Allowed Host headers: `127.0.0.1`, `localhost`, `::1` (any port), plus the `--host` value when it is not a wildcard.
- `updated_at` is set by `ProjectService.save` from an injected clock (UTC aware).
- Names from the ubiquitous language; commit trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`; one branch per task, rebase, ff-merge; deferred findings go to `plan.md` § Open points.

## Review Focus

- A request for a static path like `/../../etc/passwd` or `/%2e%2e/settings.json` never serves a file outside `src/planner/static` → test in Task 4.
- Saving a project that was trashed from another tab (draft exists, file gone, base revision > 0) is a revision conflict, not a silent re-creation → test in Task 2.
- Changing the projects folder through `PUT /settings` while a draft is open must not save that draft into the new folder → test in Task 4.
- `PUT /settings` with the masked key string (`sk-…a3f`) sent back by a client must not overwrite the real key → test in Task 3.
- A cross-site style request (POST without `X-Planner`, or `Host: evil.example`) is refused before reaching any route → test in Task 4.

---

## File structure

```
src/planner/application/ports.py      # + Draft, DraftStore
src/planner/application/views.py      # NodeView, ProjectView, build_view
src/planner/application/projects.py   # ProjectService
src/planner/application/settings.py   # + SettingsPatch, SettingsView, settings_view, apply_patch
src/planner/adapters/drafts_memory.py # InMemoryDraftStore
src/planner/adapters/storage_json/folder.py  # FolderCheck, check_folder
src/planner/adapters/web/__init__.py
src/planner/adapters/web/app.py       # create_app, routes, error mapping, security, SPA
src/planner/cli.py                    # serve
tests/application/test_views.py
tests/application/test_project_service.py
tests/application/test_settings_service.py
tests/adapters/test_api.py
tests/adapters/test_api_security.py
tests/test_cli.py                     # updated
```

---

### Task 1: Draft store and project view

**Files:** Modify `pyproject.toml` (deps), `src/planner/application/ports.py`; Create `src/planner/adapters/drafts_memory.py`, `src/planner/application/views.py`, `tests/application/test_views.py`.

**Interfaces:**
- Produces (`ports.py`): `@dataclass(frozen=True) class Draft: project: Project; base_revision: int`; `class DraftStore(Protocol)`: `get(project_id: UUID) -> Draft | None`, `put(draft: Draft) -> None`, `drop(project_id: UUID) -> None`, `clear() -> None`.
- Produces (`drafts_memory.py`): `class InMemoryDraftStore` (a dict).
- Produces (`views.py`):
  - `class NodeView(BaseModel)`: `kind: NodeKind`, `status: Status`, `progress: Progress`, `marker: ChangeMarker | None`
  - `class ProjectView(BaseModel)`: `project: Project`, `progress: Progress`, `ready_count: int`, `nodes: dict[str, NodeView]`, `ghosts: list[Node]` (deleted nodes from the saved version, only those with a `deleted` marker), `dirty: bool`, `base_revision: int`
  - `build_view(current: Project, saved: Project | None, base_revision: int) -> ProjectView`: `dirty = saved is None or current != saved`; markers from `change_markers(current, saved)`; `ready_count` = activities with status READY (reuse `summarize` logic; move `summarize` to `views.py` and import it in the repository).

- [ ] **Step 1: Write the failing tests**

```python
def test_view_of_saved_project_is_clean():
    p = project(node("n1", completed=True), node("n2", deps=["n1"]))
    v = build_view(p, p, 1)
    assert v.dirty is False and v.nodes["n2"].status is Status.READY and v.nodes["n1"].marker is None
    assert v.progress == Progress(done=1, total=2, percent=50) and v.ready_count == 1

def test_never_saved_project_is_dirty_without_markers():
    v = build_view(project(node("n1")), None, 0)
    assert v.dirty is True and v.nodes["n1"].marker is None and v.ghosts == []

def test_markers_and_ghosts():
    saved = project(node("n1"), node("n2"), node("n3", "n2"))
    current = project(node("n1", title="Changed"), node("n4"), next_node_seq=5)
    v = build_view(current, saved, 3)
    assert v.nodes["n1"].marker is ChangeMarker.MODIFIED and v.nodes["n4"].marker is ChangeMarker.ADDED
    assert [g.id for g in v.ghosts] == ["n2"] and v.base_revision == 3

def test_composite_node_view_has_subtree_progress():
    p = project(node("n1"), node("n2", "n1", completed=True), node("n3", "n1"))
    assert build_view(p, p, 1).nodes["n1"].progress == Progress(done=1, total=2, percent=50)

def test_in_memory_draft_store():
    s = InMemoryDraftStore(); d = Draft(project(), 0); s.put(d)
    assert s.get(d.project.id) is d
    s.drop(d.project.id); assert s.get(d.project.id) is None
    s.put(d); s.clear(); assert s.get(d.project.id) is None
```

- [ ] **Step 2–4:** fail (ImportError) → implement (`uv add fastapi uvicorn`, `uv add --dev httpx`) → `uv run pytest && uv run mypy src` pass.
- [ ] **Step 5: Commit** `feat(app): draft store and project view`.

---

### Task 2: ProjectService

**Files:** Create `src/planner/application/projects.py`, `tests/application/test_project_service.py`.

**Interfaces:**
- Consumes: Task 1; `ProjectRepository`, `RevisionConflict`, `ProjectNotFound`, `UnreadableProject` (phase 2); domain `new_project`, `parse_operations`, `apply_change_set`, `Origin`.
- Produces: `class ProjectService(repository: ProjectRepository, drafts: DraftStore, clock: Callable[[], datetime])` with
  - `list() -> list[ProjectSummary]`
  - `create(title: str) -> ProjectView`: new draft, base revision 0, nothing written
  - `view(project_id: UUID) -> ProjectView`: draft if present else saved; neither → `ProjectNotFound`
  - `apply_changes(project_id: UUID, operations: Sequence[Mapping[str, Any]]) -> ProjectView`: origin USER; draft created from saved if missing; `DomainError` propagates and the draft is unchanged
  - `save(project_id: UUID, force: bool = False) -> ProjectView`: no draft → view unchanged (no write); otherwise `updated_at = clock()`, `repository.save(…, None if force else draft.base_revision)`, drop draft, return the saved view. `RevisionConflict` propagates and the draft is kept.
  - `discard(project_id: UUID) -> ProjectView | None`: never saved → drop draft, return `None` (abandoned); else new draft = saved plan with the draft's chat (drop the draft entirely if its chat equals the saved chat); return view
  - `trash(project_id: UUID) -> None`: drop draft; trash file if it exists; neither → `ProjectNotFound`

Use the real `JsonProjectRepository` on `tmp_path` in these tests (ruling: simpler and more faithful than a fake; the repository is already tested on its own).

- [ ] **Step 1: Write the failing tests**

```python
@pytest.fixture
def svc(tmp_path): return ProjectService(JsonProjectRepository(tmp_path), InMemoryDraftStore(), lambda: T1)

def test_create_is_draft_only(svc, tmp_path):
    v = svc.create("New project")
    assert v.dirty and v.base_revision == 0 and list(tmp_path.glob("*.json")) == []

def test_change_then_save_writes_and_cleans(svc):
    pid = svc.create("P").project.id
    v = svc.apply_changes(pid, [{"op": "add_node", "node": {"id": "n1", "title": "A"}}])
    assert v.nodes["n1"].marker is None and v.dirty     # never saved: no markers
    saved = svc.save(pid)
    assert saved.dirty is False and saved.project.revision == 1 and saved.project.updated_at == T1
    assert [s.id for s in svc.list()] == [pid]

def test_markers_after_first_save(svc):
    pid = svc.create("P").project.id; svc.save(pid)
    v = svc.apply_changes(pid, [{"op": "add_node", "node": {"id": "n1", "title": "A"}}])
    assert v.nodes["n1"].marker is ChangeMarker.ADDED

def test_invalid_change_keeps_draft(svc):
    pid = svc.create("P").project.id
    with pytest.raises(DomainError): svc.apply_changes(pid, [{"op": "delete_node", "id": "n9"}])
    assert svc.view(pid).project.nodes == []

def test_user_can_complete(svc):
    pid = svc.create("P").project.id
    svc.apply_changes(pid, [{"op": "add_node", "node": {"id": "n1", "title": "A"}}])
    v = svc.apply_changes(pid, [{"op": "set_completed", "id": "n1", "completed": True}])
    assert v.nodes["n1"].status is Status.COMPLETED

def test_conflict_keeps_draft_and_force_overwrites(svc, tmp_path):
    pid = svc.create("P").project.id; svc.save(pid)
    other = ProjectService(JsonProjectRepository(tmp_path), InMemoryDraftStore(), lambda: T1)
    other.apply_changes(pid, [{"op": "update_project", "changes": {"title": "Other"}}]); other.save(pid)
    svc.apply_changes(pid, [{"op": "update_project", "changes": {"title": "Mine"}}])
    with pytest.raises(RevisionConflict): svc.save(pid)
    assert svc.view(pid).project.title == "Mine"
    assert svc.save(pid, force=True).project.title == "Mine"

def test_save_after_trash_elsewhere_is_conflict(svc, tmp_path):
    pid = svc.create("P").project.id; svc.save(pid)
    svc.apply_changes(pid, [{"op": "update_project", "changes": {"title": "X"}}])
    JsonProjectRepository(tmp_path).trash(pid)
    with pytest.raises(RevisionConflict): svc.save(pid)

def test_discard_keeps_chat_and_reverts_plan(svc):
    pid = svc.create("P").project.id; svc.save(pid)
    draft = svc._drafts  # tests may add chat through the draft store
    svc.apply_changes(pid, [{"op": "update_project", "changes": {"title": "X"}}])
    d = draft.get(pid); msg = ChatMessage(role="user", content="hi", created_at=T1)
    draft.put(Draft(d.project.model_copy(update={"chat": [msg]}), d.base_revision))
    v = svc.discard(pid)
    assert v.project.title == "P" and v.project.chat == [msg] and v.dirty

def test_discard_without_chat_changes_drops_draft(svc):
    pid = svc.create("P").project.id; svc.save(pid)
    svc.apply_changes(pid, [{"op": "update_project", "changes": {"title": "X"}}])
    assert svc.discard(pid).dirty is False

def test_discard_never_saved_abandons(svc):
    pid = svc.create("P").project.id
    assert svc.discard(pid) is None
    with pytest.raises(ProjectNotFound): svc.view(pid)

def test_save_without_draft_is_noop(svc):
    pid = svc.create("P").project.id; svc.save(pid)
    assert svc.save(pid).project.revision == 1

def test_trash(svc):
    pid = svc.create("P").project.id; svc.save(pid); svc.trash(pid)
    assert svc.list() == []
    with pytest.raises(ProjectNotFound): svc.trash(pid)
```

(`T1` = an aware datetime constant defined in the test module; expose the draft store as `svc._drafts` only through the constructor argument — tests keep their own reference instead of reaching into the service.)

- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5: Tick "In-memory draft store; ProjectService…"; commit** `feat(app): project service with draft lifecycle`.

---

### Task 3: Settings service and folder check

**Files:** Create `src/planner/adapters/storage_json/folder.py`, `tests/application/test_settings_service.py`; Modify `src/planner/application/settings.py`.

**Interfaces:**
- Produces (`folder.py`): `class FolderCheck(BaseModel)`: `path: str`, `exists: bool`, `writable: bool`, `created: bool`; `class InvalidFolder(Exception)`; `check_folder(path: str, create: bool) -> FolderCheck`: `Path(path).expanduser().resolve()`; an existing non-directory → `InvalidFolder`; missing and `create` → `mkdir(parents=True)`; writable = `os.access(W_OK)`.
- Produces (`settings.py`):
  - `class SourcedView(BaseModel)`: `value: str | None`, `source: Source`
  - `class SettingsView(BaseModel)`: `settings_path: str`, `projects_dir`, `language`, `provider`, `model`, `base_url: SourcedView`, `api_keys: dict[Provider, SourcedView]` (masked), `needs_onboarding: bool`
  - `settings_view(resolved: ResolvedSettings, path: Path) -> SettingsView`
  - `class SettingsPatch(BaseModel, extra="forbid")`: optional `projects_dir`, `language`, `provider`, `model`, `base_url`, `api_keys: dict[Provider, str | None]` (repr hidden, errors hide input)
  - `apply_patch(file: Settings, patch: SettingsPatch) -> Settings`: only fields set in the patch change; `api_keys` entries merge per provider; `None` clears; a value equal to `mask_key(current)` or containing `…` is ignored (the client echoed the masked form)

- [ ] **Step 1: Write the failing tests**

```python
def test_check_folder_create_and_writable(tmp_path):
    r = check_folder(str(tmp_path / "a" / "b"), create=True)
    assert r.created and r.exists and r.writable and Path(r.path).is_dir()

def test_check_folder_missing_without_create(tmp_path):
    r = check_folder(str(tmp_path / "x"), create=False)
    assert (r.exists, r.created) == (False, False)

def test_check_folder_on_a_file_is_invalid(tmp_path):
    (tmp_path / "f").write_text("x")
    with pytest.raises(InvalidFolder): check_folder(str(tmp_path / "f"), create=True)

def test_settings_view_masks_and_flags_onboarding(tmp_path):
    r = resolve_settings(Settings(llm=LlmSettings(provider="anthropic", api_keys={"anthropic": SECRET})), {}, CliOverrides())
    v = settings_view(r, tmp_path / "s.json")
    assert v.needs_onboarding and v.api_keys[Provider.ANTHROPIC].value == mask_key(SECRET)
    assert SECRET not in v.model_dump_json()

def test_patch_changes_only_given_fields():
    f = Settings(projects_dir="/a", llm=LlmSettings(model="m"))
    out = apply_patch(f, SettingsPatch(language="it"))
    assert (out.projects_dir, out.language, out.llm.model) == ("/a", Language.IT, "m")

def test_patch_merges_keys_clears_and_ignores_masked_echo():
    f = Settings(llm=LlmSettings(api_keys={"anthropic": SECRET, "openai": "sk-openai-xxxxxx"}))
    out = apply_patch(f, SettingsPatch(api_keys={"anthropic": mask_key(SECRET), "openai": None, "xai": "xai-key-123456"}))
    assert out.llm.api_keys == {Provider.ANTHROPIC: SECRET, Provider.OPENAI: None, Provider.XAI: "xai-key-123456"}
```

- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5: Commit** `feat(app): settings view, patching and folder check`.

---

### Task 4: Web adapter (REST API, security, SPA)

**Files:** Create `src/planner/adapters/web/{__init__,app}.py`, `tests/adapters/test_api.py`, `tests/adapters/test_api_security.py`; Create `docs/wiki/adr/0010-concurrency-and-local-security.md`; Modify `docs/wiki/05-architecture.md`, `docs/wiki/06-non-functional-requirements.md`.

**Interfaces:**
- Consumes: Tasks 1–3; `JsonSettingsStore`, `SettingsError` (phase 2).
- Produces: `create_app(settings_store: JsonSettingsStore, *, static_dir: Path, allowed_hosts: Sequence[str] = ("127.0.0.1", "localhost", "::1"), clock: Callable[[], datetime] = <utc now>) -> FastAPI`.

Routes (all `async def`, prefix `/api`): exactly the table in wiki 05 except `/settings/test-llm` and `/projects/{id}/chat` (phase 4). Bodies: `POST /projects {"title": str}`; `POST /projects/{id}/changes {"operations": [..]}`; `POST /projects/{id}/save {"force": bool = false}`; `POST /settings/validate-folder {"path": str, "create": bool = false}`; `PUT /settings` = `SettingsPatch` (validated with `check_folder(create=False)` when `projects_dir` is set: must exist and be writable, else 422 `invalid_folder`). Responses: `ProjectView`, `list[ProjectSummary]`, `SettingsView`, `FolderCheck`; `discard` returns `{"abandoned": true}` or the view; `DELETE` returns 204. Each request resolves settings via the store; project routes without a projects folder → 409 `no_projects_dir`. After `PUT /settings`, if the resolved projects folder changed, `drafts.clear()`.

SPA: `GET /{path:path}` (registered last, non-`/api`): serve the file under `static_dir` if it resolves inside it (`resolved.is_relative_to(static_dir.resolve())`), else `index.html` if present, else a small HTML placeholder "Frontend not built yet: run `npm run build` in frontend/" with status 200. Unknown `/api/...` paths → 404 JSON error.

Security: `TrustedHostMiddleware(allowed_hosts=…)`; a middleware returning 403 for `/api` requests whose method is not GET/HEAD and that lack `X-Planner: 1`.

- [ ] **Step 1: Write the failing tests** (`TestClient(app, base_url="http://127.0.0.1")`, default headers `{"X-Planner": "1"}`; app built on `tmp_path` settings store with `projects_dir` pointing to a `tmp_path` folder)

`test_api.py`:
```python
def test_settings_get_masks_keys_and_onboarding(client_no_folder): ...  # needs_onboarding True, no key in body
def test_projects_require_folder(client_no_folder):   # GET /api/projects -> 409 no_projects_dir
def test_onboarding_flow(client_no_folder, tmp_path):  # validate-folder create -> PUT settings -> GET /api/projects == []
def test_put_settings_rejects_missing_folder(client):  # 422 invalid_folder
def test_create_change_save_list(client):              # POST /projects -> changes add_node -> save -> GET /projects lists it, revision 1
def test_domain_error_is_422_with_op_index(client):    # changes [{op:delete_node,id:n9}] -> 422, error.code unknown_node, op_index 0
def test_invalid_operation_payload_is_422(client):     # {"op":"explode"} -> 422 invalid_value
def test_conflict_is_409_with_revisions(client, repo): # save elsewhere, then save -> 409 revision_conflict expected 1 actual 2; force -> 200
def test_discard_never_saved_abandons(client):         # {"abandoned": true}; GET -> 404
def test_delete_moves_to_trash(client, folder):        # 204; .trash has file
def test_unknown_project_404(client)
def test_unreadable_project_422(client, folder)        # write broken <uuid>.json -> GET -> 422 unreadable
def test_folder_change_clears_drafts(client, tmp_path):  # draft open in A, PUT settings folder B, GET project -> 404 and nothing written to B
def test_all_routes_are_async(app):                    # every APIRoute.endpoint is a coroutine function
```
`test_api_security.py`:
```python
def test_post_without_custom_header_is_403(client):    # POST /api/projects without X-Planner -> 403 forbidden
def test_get_without_header_is_allowed(client)
def test_foreign_host_rejected(app):                   # TestClient(base_url="http://evil.example") GET /api/settings -> 400
def test_static_traversal_blocked(app_with_static, tmp_path):  # /../secret.txt and /%2e%2e/secret.txt never return the secret's content
def test_spa_fallback_and_placeholder(...)             # unknown path -> index.html content; without static dir -> placeholder 200
def test_unknown_api_path_is_json_404(client)
```

Write each test with concrete requests and assertions as in the comments.

- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5: Docs.** ADR-0010 (async routes in a single event loop serialize requests, replacing a repository lock; Host allow-list + `X-Planner` header; alternatives: threadpool + per-project locks, CSRF tokens). Wiki 05: request/response bodies, error format, `X-Planner` header, discard response. Wiki 06: add N14 (local hardening). In plan.md tick "Serialize saves…" (note: by ADR-0010), "REST API…", "Static SPA serving"; commit `feat(api): REST API, local hardening and SPA serving`.

---

### Task 5: `planner` starts the server

**Files:** Modify `src/planner/cli.py`, `tests/test_cli.py`, `docs/wiki/plan.md`.

**Interfaces:**
- Consumes: `create_app` (Task 4).
- Produces: `main()` now, after loading settings and printing them: builds the app (`static_dir = Path(planner.__file__).parent / "static"`, allowed hosts = defaults + `--host` unless it is `0.0.0.0`/`::`), schedules `webbrowser.open(f"http://{browser_host}:{port}")` after ~1 s via `threading.Timer` unless `--no-browser` (`browser_host` = `127.0.0.1` for wildcard hosts), then `uvicorn.run(app, host, port, log_level)`; returns 0. `--log-level` choices `critical, error, warning, info, debug` (case-insensitive). The "Web server: available from phase 3." line is removed; a line `Planner running at http://…` is printed instead.

- [ ] **Step 1: Update/add failing tests** (autouse fixture monkeypatches `planner.cli.uvicorn.run` and `planner.cli.threading.Timer` with recorders)

```python
def test_main_runs_server_with_flags(tmp_path, runs):
    assert main(["--config", str(tmp_path / "s.json"), "--port", "9000", "--log-level", "DEBUG"]) == 0
    assert runs.server == {"host": "127.0.0.1", "port": 9000, "log_level": "debug"}
    assert runs.browser == "http://127.0.0.1:9000"

def test_no_browser(tmp_path, runs):
    main(["--config", str(tmp_path / "s.json"), "--no-browser"]); assert runs.browser is None

def test_wildcard_host_opens_localhost(tmp_path, runs):
    main(["--config", str(tmp_path / "s.json"), "--host", "0.0.0.0"]); assert runs.browser == "http://127.0.0.1:8765"

def test_invalid_log_level_exits(tmp_path):
    with pytest.raises(SystemExit): main(["--config", str(tmp_path / "s.json"), "--log-level", "loud"])
```
Existing phase 2 CLI tests keep passing with the recorders.

- [ ] **Step 2–4:** fail → implement → pass; manual smoke: `uv run planner --no-browser --port 8799 --config <tmp>` in background, `curl -s http://127.0.0.1:8799/api/settings` returns JSON, then stop it.
- [ ] **Step 5: Phase gate** `uv run pytest --cov=planner --cov-fail-under=90 && uv run ruff check && uv run ruff format --check && uv run mypy src`.
- [ ] **Step 6: Tick the CLI server task in plan.md; commit** `feat(cli): planner serves the app and opens the browser`.
