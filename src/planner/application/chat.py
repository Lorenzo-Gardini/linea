"""Chat use case: the assistant edits the draft (docs/wiki/05-architecture.md § Chat data flow)."""

from collections.abc import Callable
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from planner.application.ports import (
    Draft,
    DraftStore,
    LLMPlanner,
    PlannerInvalid,
    ProjectNotFound,
    ProjectRepository,
)
from planner.application.projects import ProjectService
from planner.application.views import ProjectView
from planner.domain import (
    ChangeMarker,
    ChatMessage,
    DomainError,
    Operation,
    Origin,
    Role,
    apply_change_set,
    change_markers,
)


class ChangeSummary(BaseModel):
    added: int = 0
    modified: int = 0
    deleted: int = 0


class ChatResult(BaseModel):
    view: ProjectView
    reply: str
    summary: ChangeSummary


class ChatService:
    def __init__(
        self,
        repository: ProjectRepository,
        drafts: DraftStore,
        planner: LLMPlanner,
        clock: Callable[[], datetime],
    ) -> None:
        self._projects = ProjectService(repository, drafts, clock)
        self._drafts = drafts
        self._planner = planner
        self._clock = clock

    async def send(self, project_id: UUID, message: str) -> ChatResult:
        draft = self._projects.draft_or_saved(project_id)
        history = list(draft.project.chat)
        asked = ChatMessage(role=Role.USER, content=message, created_at=self._clock())
        snapshot = draft.project.model_copy(update={"chat": [*history, asked]})
        # stored before the await: the user message stays even if the assistant fails
        self._drafts.put(Draft(snapshot, draft.base_revision))

        def validate(operations: list[Operation]) -> None:
            current = self._drafts.get(project_id)
            apply_change_set(current.project if current else snapshot, operations, Origin.LLM)

        reply = await self._planner.respond(snapshot, history, message, validate)

        # other requests may have run during the await (ADR-0010): apply on the draft as it is now
        current = self._drafts.get(project_id)
        if current is None:
            raise ProjectNotFound(str(project_id))
        try:
            changed = apply_change_set(current.project, reply.operations, Origin.LLM)
        except DomainError as e:
            raise PlannerInvalid(
                "The assistant's changes could not be applied: the plan changed while it was "
                "thinking; ask again"
            ) from e
        answered = ChatMessage(role=Role.ASSISTANT, content=reply.message, created_at=self._clock())
        final = changed.model_copy(update={"chat": [*current.project.chat, answered]})
        self._drafts.put(Draft(final, current.base_revision))
        markers = list(change_markers(changed, current.project).values())
        summary = ChangeSummary(
            added=markers.count(ChangeMarker.ADDED),
            modified=markers.count(ChangeMarker.MODIFIED),
            deleted=markers.count(ChangeMarker.DELETED),
        )
        return ChatResult(
            view=self._projects.view(project_id), reply=reply.message, summary=summary
        )
