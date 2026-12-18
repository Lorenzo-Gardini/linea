"""Ports: what the application needs from the outside world (docs/wiki/05-architecture.md)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from planner.application.settings import ResolvedSettings, Settings
from planner.domain import ChatMessage, Operation, Progress, Project


class ProjectSummary(BaseModel):
    """What the home screen shows for one project file."""

    model_config = ConfigDict(frozen=True)
    id: UUID
    title: str
    goal_excerpt: str = ""
    updated_at: datetime | None = None
    revision: int = 0
    progress: Progress = Progress(done=0, total=0, percent=0)
    ready_count: int = 0
    next_ready_title: str | None = None  # the next stop (domain `next_ready`)
    readable: bool = True
    error: str | None = None


class RevisionConflict(Exception):
    def __init__(self, expected: int, actual: int) -> None:
        super().__init__(f"project changed on disk: expected revision {expected}, found {actual}")
        self.expected = expected
        self.actual = actual


class ProjectNotFound(Exception):
    pass


class UnreadableProject(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class ProjectRepository(Protocol):
    def list_summaries(self) -> list[ProjectSummary]: ...

    def get(self, project_id: UUID) -> Project | None: ...

    def save(self, project: Project, expected_revision: int | None) -> Project: ...

    def trash(self, project_id: UUID) -> None: ...


class SettingsStore(Protocol):
    def load(self) -> ResolvedSettings: ...

    def save(self, settings: Settings) -> None: ...


@dataclass(frozen=True)
class Draft:
    """The working copy of a project and the saved revision it is based on (ADR-0005)."""

    project: Project
    base_revision: int


class DraftStore(Protocol):
    def get(self, project_id: UUID) -> Draft | None: ...

    def put(self, draft: Draft) -> None: ...

    def drop(self, project_id: UUID) -> None: ...

    def clear(self) -> None: ...


class PlannerReply(BaseModel):
    """The assistant's answer: chat text plus a change set already validated by the caller."""

    message: str
    operations: list[Operation]


class PlannerError(Exception):
    """The assistant could not produce an answer (provider failure, timeout); key-free."""


class PlannerInvalid(PlannerError):
    """The assistant's change set was still invalid after the retries (docs/wiki/09)."""


class LlmNotConfigured(Exception):
    """No provider, model or API key is configured."""


class PlannerTool(Protocol):
    """A future read-only tool the assistant may call before answering (docs/wiki/09)."""

    name: str
    description: str
    args_schema: type[BaseModel]

    async def run(self, args: BaseModel, project: Project) -> str: ...


class ToolRegistry(Protocol):
    def tools(self) -> list[PlannerTool]: ...


class LLMPlanner(Protocol):
    async def respond(
        self,
        project: Project,
        history: list[ChatMessage],
        user_message: str,
        validate: Callable[[list[Operation]], None],
    ) -> PlannerReply: ...
