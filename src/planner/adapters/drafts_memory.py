from uuid import UUID

from planner.application.ports import Draft


class InMemoryDraftStore:
    """Drafts live in the server process; a restart loses unsaved drafts (ADR-0005)."""

    def __init__(self) -> None:
        self._drafts: dict[UUID, Draft] = {}

    def get(self, project_id: UUID) -> Draft | None:
        return self._drafts.get(project_id)

    def put(self, draft: Draft) -> None:
        self._drafts[draft.project.id] = draft

    def drop(self, project_id: UUID) -> None:
        self._drafts.pop(project_id, None)

    def clear(self) -> None:
        self._drafts.clear()
