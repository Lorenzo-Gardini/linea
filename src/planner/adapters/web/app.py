"""Local REST API and SPA serving (docs/wiki/05-architecture.md, ADR-0010).

All routes are `async def`: the app runs in a single event loop, so requests never run in
parallel threads and a save cannot interleave with another one (ADR-0010).
"""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from planner.adapters.config.store import JsonSettingsStore, SettingsError
from planner.adapters.drafts_memory import InMemoryDraftStore
from planner.adapters.storage_json import JsonProjectRepository
from planner.adapters.storage_json.folder import FolderCheck, InvalidFolder, check_folder
from planner.application.ports import (
    ProjectNotFound,
    ProjectSummary,
    RevisionConflict,
    UnreadableProject,
)
from planner.application.projects import ProjectService
from planner.application.settings import SettingsPatch, SettingsView, apply_patch, settings_view
from planner.application.views import ProjectView
from planner.domain import DomainError

DEFAULT_HOSTS = ("127.0.0.1", "localhost", "[::1]")  # Starlette keeps IPv6 brackets in the Host
SAFE_METHODS = {"GET", "HEAD"}
PLACEHOLDER = (
    "<!doctype html><title>Planner</title><p>Frontend not built yet: run "
    "<code>npm run build</code> in <code>frontend/</code>. The API is available under /api.</p>"
)


class NoProjectsDir(Exception):
    pass


class CreateProject(BaseModel):
    title: str


class ChangeRequest(BaseModel):
    operations: list[dict[str, Any]]


class SaveRequest(BaseModel):
    force: bool = False


class FolderRequest(BaseModel):
    path: str
    create: bool = False


def _error(status: int, code: str, message: str, **extra: Any) -> JSONResponse:
    body = {"code": code, "message": message, "op_index": None, **extra}
    return JSONResponse({"error": body}, status_code=status)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def create_app(
    settings_store: JsonSettingsStore,
    *,
    static_dir: Path,
    allowed_hosts: Sequence[str] = DEFAULT_HOSTS,
    clock: Callable[[], datetime] = _utc_now,
) -> FastAPI:
    # no Swagger docs: they load assets from a CDN, outbound traffic not allowed by N3
    app = FastAPI(title="Planner", docs_url=None, openapi_url=None, redoc_url=None)
    drafts = InMemoryDraftStore()

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(allowed_hosts))

    @app.middleware("http")
    async def require_custom_header(request: Request, call_next: Any) -> Response:
        # A custom header forces a CORS preflight, which this server never approves,
        # so web pages in the user's browser cannot change anything here.
        if (
            request.url.path.startswith("/api")
            and request.method not in SAFE_METHODS
            and request.headers.get("x-planner") != "1"
        ):
            return _error(403, "forbidden", "missing X-Planner header")
        response: Response = await call_next(request)
        return response

    def service() -> ProjectService:
        folder = settings_store.load().projects_dir.value
        if folder is None:
            raise NoProjectsDir
        return ProjectService(JsonProjectRepository(folder), drafts, clock)

    # --- error mapping -------------------------------------------------------------------
    @app.exception_handler(DomainError)
    async def domain_error(_: Request, e: DomainError) -> JSONResponse:
        return _error(422, e.code, e.message, op_index=e.op_index)

    @app.exception_handler(ProjectNotFound)
    async def not_found(_: Request, e: ProjectNotFound) -> JSONResponse:
        return _error(404, "not_found", f"project {e} not found")

    @app.exception_handler(UnreadableProject)
    async def unreadable(_: Request, e: UnreadableProject) -> JSONResponse:
        return _error(422, "unreadable", e.reason)

    @app.exception_handler(RevisionConflict)
    async def conflict(_: Request, e: RevisionConflict) -> JSONResponse:
        return _error(409, "revision_conflict", str(e), expected=e.expected, actual=e.actual)

    @app.exception_handler(NoProjectsDir)
    async def no_folder(_: Request, e: NoProjectsDir) -> JSONResponse:
        return _error(409, "no_projects_dir", "choose a projects folder first")

    @app.exception_handler(InvalidFolder)
    async def invalid_folder(_: Request, e: InvalidFolder) -> JSONResponse:
        return _error(422, "invalid_folder", str(e))

    @app.exception_handler(SettingsError)
    async def settings_error(_: Request, e: SettingsError) -> JSONResponse:
        return _error(500, "settings_error", str(e))

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, e: RequestValidationError) -> JSONResponse:
        # built from loc + msg only: pydantic's default output echoes the input (maybe a key)
        first = e.errors()[0] if e.errors() else {"loc": (), "msg": "invalid request"}
        # first two parts only (body.api_keys): deeper parts can be dict keys the user typed
        where = ".".join(str(part) for part in first["loc"][:2])
        return _error(422, "invalid_request", f"{where}: {first['msg']}")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, e: StarletteHTTPException) -> JSONResponse:
        code = "not_found" if e.status_code == 404 else f"http_{e.status_code}"
        return _error(e.status_code, code, str(e.detail))

    # --- settings ------------------------------------------------------------------------
    @app.get("/api/settings")
    async def get_settings() -> SettingsView:
        return settings_view(settings_store.load(), settings_store.path)

    @app.put("/api/settings")
    async def put_settings(patch: SettingsPatch) -> SettingsView:
        if "projects_dir" in patch.model_fields_set and patch.projects_dir is not None:
            check = check_folder(patch.projects_dir, create=False)
            if not (check.exists and check.writable):
                raise InvalidFolder(f"{check.path} does not exist or is not writable")
            patch = patch.model_copy(update={"projects_dir": check.path})
        before = settings_store.load().projects_dir.value
        settings_store.save(apply_patch(settings_store.read_file(), patch))
        resolved = settings_store.load()
        if resolved.projects_dir.value != before:
            drafts.clear()  # drafts belong to the old folder and must never be saved elsewhere
        return settings_view(resolved, settings_store.path)

    @app.post("/api/settings/validate-folder")
    async def validate_folder(body: FolderRequest) -> FolderCheck:
        return check_folder(body.path, body.create)

    # --- projects ------------------------------------------------------------------------
    @app.get("/api/projects")
    async def list_projects() -> list[ProjectSummary]:
        return service().list()

    @app.post("/api/projects", status_code=201)
    async def create_project(body: CreateProject) -> ProjectView:
        return service().create(body.title)

    @app.get("/api/projects/{project_id}")
    async def get_project(project_id: UUID) -> ProjectView:
        return service().view(project_id)

    @app.post("/api/projects/{project_id}/changes")
    async def change_project(project_id: UUID, body: ChangeRequest) -> ProjectView:
        return service().apply_changes(project_id, body.operations)

    @app.post("/api/projects/{project_id}/save")
    async def save_project(project_id: UUID, body: SaveRequest | None = None) -> ProjectView:
        return service().save(project_id, force=body.force if body else False)

    @app.post("/api/projects/{project_id}/discard", response_model=None)
    async def discard_project(project_id: UUID) -> ProjectView | dict[str, bool]:
        view = service().discard(project_id)
        return {"abandoned": True} if view is None else view

    @app.delete("/api/projects/{project_id}", status_code=204)
    async def delete_project(project_id: UUID) -> Response:
        service().trash(project_id)
        return Response(status_code=204)

    # --- SPA -----------------------------------------------------------------------------
    static_root = static_dir.resolve()

    @app.get("/{path:path}", include_in_schema=False, response_model=None)
    async def spa(path: str) -> Response:
        if path == "api" or path.startswith("api/"):
            return _error(404, "not_found", f"/{path} does not exist")
        candidate = (static_root / path).resolve()
        if path and candidate.is_file() and candidate.is_relative_to(static_root):
            return FileResponse(candidate)
        index = static_root / "index.html"
        return FileResponse(index) if index.is_file() else HTMLResponse(PLACEHOLDER)

    return app
