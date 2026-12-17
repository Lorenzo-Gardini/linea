"""Project use cases around the draft lifecycle (docs/wiki/03-domain-model.md § Draft lifecycle)."""

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from typing import Any
from uuid import UUID

from planner.application.ports import (
    Draft,
    DraftStore,
    ProjectNotFound,
    ProjectRepository,
    ProjectSummary,
)
from planner.application.views import ProjectView, build_view
from planner.domain import Origin, Project, apply_change_set, new_project, parse_operations


class ProjectService:
    def __init__(
        self, repository: ProjectRepository, drafts: DraftStore, clock: Callable[[], datetime]
    ) -> None:
        self._repository = repository
        self._drafts = drafts
        self._clock = clock

    def list(self) -> list[ProjectSummary]:
        return self._repository.list_summaries()

    def create(self, title: str) -> ProjectView:
        draft = Draft(new_project(title, self._clock()), base_revision=0)
        self._drafts.put(draft)
        return build_view(draft.project, None, 0)

    def view(self, project_id: UUID) -> ProjectView:
        draft = self._drafts.get(project_id)
        saved = self._repository.get(project_id)
        if draft is not None:
            return build_view(draft.project, saved, draft.base_revision)
        if saved is None:
            raise ProjectNotFound(str(project_id))
        return build_view(saved, saved, saved.revision)

    def apply_changes(
        self, project_id: UUID, operations: Sequence[Mapping[str, Any]]
    ) -> ProjectView:
        draft = self._draft_or_saved(project_id)
        changed = apply_change_set(draft.project, parse_operations(operations), Origin.USER)
        self._drafts.put(Draft(changed, draft.base_revision))
        return self.view(project_id)

    def save(self, project_id: UUID, force: bool = False) -> ProjectView:
        draft = self._drafts.get(project_id)
        if draft is None:
            return self.view(project_id)
        project = draft.project.model_copy(update={"updated_at": self._clock()})
        saved = self._repository.save(project, None if force else draft.base_revision)
        self._drafts.drop(project_id)  # only after a successful save: a conflict keeps the draft
        return build_view(saved, saved, saved.revision)

    def discard(self, project_id: UUID) -> ProjectView | None:
        """Revert the plan to the saved version, keeping chat. None: never-saved, abandoned."""
        draft = self._drafts.get(project_id)
        saved = self._repository.get(project_id)
        if saved is None:
            if draft is None:
                raise ProjectNotFound(str(project_id))
            self._drafts.drop(project_id)
            return None
        if draft is None or draft.project.chat == saved.chat:
            self._drafts.drop(project_id)
        else:
            reverted = saved.model_copy(update={"chat": draft.project.chat})
            self._drafts.put(Draft(reverted, saved.revision))
        return self.view(project_id)

    def trash(self, project_id: UUID) -> None:
        had_draft = self._drafts.get(project_id) is not None
        saved = self._repository.get(project_id)  # may raise UnreadableProject: keep the draft then
        if saved is not None:
            self._repository.trash(project_id)
        elif not had_draft:
            raise ProjectNotFound(str(project_id))
        self._drafts.drop(project_id)

    def _draft_or_saved(self, project_id: UUID) -> Draft:
        draft = self._drafts.get(project_id)
        if draft is not None:
            return draft
        saved: Project | None = self._repository.get(project_id)
        if saved is None:
            raise ProjectNotFound(str(project_id))
        return Draft(saved, saved.revision)
