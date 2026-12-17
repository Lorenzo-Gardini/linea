"""Projects as one JSON file each, plus a trash folder (ADR-0007)."""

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
from planner.domain import Project


class JsonProjectRepository:
    def __init__(self, root: Path) -> None:
        self.root = root

    def _file(self, project_id: UUID) -> Path:
        return self.root / f"{project_id}.json"

    def _read(self, path: Path) -> Project:
        try:
            return load_project(path.read_text(encoding="utf-8"))
        except Exception as e:  # any parse/validation failure means "unreadable", never "fix it"
            raise UnreadableProject(f"{path.name}: {e}") from e

    def list_summaries(self) -> list[ProjectSummary]:
        raise NotImplementedError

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
