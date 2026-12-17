"""Projects as one JSON file each, plus a trash folder (ADR-0007)."""

import contextlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from planner.adapters.atomic import write_atomic
from planner.adapters.storage_json.codec import dump_project, load_project
from planner.application.ports import (
    ProjectNotFound,
    ProjectSummary,
    RevisionConflict,
    UnreadableProject,
)
from planner.domain import NodeKind, Project, Status, kind, progress, status

INDEX_SCHEMA_VERSION = 1


class _IndexEntry(ProjectSummary):
    # file fingerprint: the entry is reused while the file's (mtime_ns, size) is unchanged
    mtime_ns: int
    size: int


def summarize(project: Project) -> ProjectSummary:
    ready = [
        n
        for n in project.nodes
        if kind(project, n.id) is NodeKind.ACTIVITY and status(project, n.id) is Status.READY
    ]
    return ProjectSummary(
        id=project.id,
        title=project.title,
        goal_excerpt=project.goal[:160],
        updated_at=project.updated_at,
        revision=project.revision,
        progress=progress(project),
        ready_count=len(ready),
    )


class JsonProjectRepository:
    def __init__(self, root: Path) -> None:
        self.root = root

    def _file(self, project_id: UUID) -> Path:
        return self.root / f"{project_id}.json"

    def _read(self, path: Path) -> Project:
        try:
            project = load_project(path.read_text(encoding="utf-8"))
        except Exception as e:  # any parse/validation failure means "unreadable", never "fix it"
            raise UnreadableProject(f"{path.name}: {e}") from e
        if str(project.id) != path.stem:  # a copied file would otherwise overwrite the original
            raise UnreadableProject(f"{path.name}: contains project {project.id}")
        return project

    def list_summaries(self) -> list[ProjectSummary]:
        entries = self._refresh_index()
        readable = sorted(
            (e for e in entries if e.readable),
            key=lambda e: e.updated_at or datetime.min.replace(tzinfo=UTC),
            reverse=True,
        )
        unreadable = sorted((e for e in entries if not e.readable), key=lambda e: e.title)
        return [
            ProjectSummary(**e.model_dump(exclude={"mtime_ns", "size"}))
            for e in readable + unreadable
        ]

    def _project_files(self) -> dict[UUID, Path]:
        if not self.root.is_dir():
            return {}
        files: dict[UUID, Path] = {}
        for path in self.root.glob("*.json"):
            try:
                project_id = UUID(path.stem)
            except ValueError:
                continue  # not a project file (index.json, notes.json, ...)
            if str(project_id) == path.stem:
                files[project_id] = path
        return files

    def _read_index(self) -> dict[UUID, _IndexEntry]:
        try:
            data = json.loads((self.root / "index.json").read_text(encoding="utf-8"))
            if data.get("schema_version") != INDEX_SCHEMA_VERSION:
                return {}
            entries = [_IndexEntry.model_validate(e) for e in data["projects"]]
        except Exception:  # missing or corrupt index: it is only a cache, rebuild it
            return {}
        return {e.id: e for e in entries}

    def _refresh_index(self, changed: UUID | None = None) -> list[_IndexEntry]:
        """Reuse index entries whose file fingerprint is unchanged; re-read the others."""
        old = self._read_index()
        entries: list[_IndexEntry] = []
        for project_id, path in self._project_files().items():
            st = path.stat()
            cached = old.get(project_id)
            if (
                cached is not None
                and cached.readable  # unreadable files may become readable (upgrade, chmod)
                and project_id != changed
                and (cached.mtime_ns, cached.size) == (st.st_mtime_ns, st.st_size)
            ):
                entries.append(cached)
                continue
            try:
                summary = summarize(self._read(path))
            except UnreadableProject as e:
                summary = ProjectSummary(
                    id=project_id, title=path.name, readable=False, error=e.reason
                )
            entries.append(
                _IndexEntry(**summary.model_dump(), mtime_ns=st.st_mtime_ns, size=st.st_size)
            )
        if {e.id: e for e in entries} != old and self.root.is_dir():
            data = {
                "schema_version": INDEX_SCHEMA_VERSION,
                "projects": [e.model_dump(mode="json") for e in entries],
            }
            with contextlib.suppress(OSError):  # only a cache: a failed write must never block
                write_atomic(
                    self.root / "index.json", json.dumps(data, indent=2, ensure_ascii=False)
                )
        return entries

    def get(self, project_id: UUID) -> Project | None:
        path = self._file(project_id)
        return self._read(path) if path.exists() else None

    def save(self, project: Project, expected_revision: int | None) -> Project:
        path = self._file(project.id)
        on_disk = self._read(path).revision if path.exists() else 0
        if expected_revision is not None and expected_revision != on_disk:
            raise RevisionConflict(expected_revision, on_disk)
        saved = project.model_copy(update={"revision": on_disk + 1})
        self.root.mkdir(parents=True, exist_ok=True)
        write_atomic(path, dump_project(saved))
        self._refresh_index(changed=project.id)  # project file first, index second
        return saved

    def trash(self, project_id: UUID) -> None:
        path = self._file(project_id)
        if not path.exists():
            raise ProjectNotFound(str(project_id))
        trash = self.root / ".trash"
        trash.mkdir(exist_ok=True)
        target = trash / path.name
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
        n = 1
        while target.exists():  # never overwrite an earlier trashed copy
            target = trash / f"{project_id}-{stamp}-{n}.json"
            n += 1
        os.replace(path, target)
        self._refresh_index()
