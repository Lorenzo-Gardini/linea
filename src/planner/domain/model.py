import datetime as dt
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    ValidationError,
)

from planner.domain.errors import DomainError, ErrorCode


def _not_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be blank")
    return value


def _iso_date(value: object) -> object:
    """A date or an ISO `YYYY-MM-DD` string; no numbers, no datetimes (they hide a time zone)."""
    if isinstance(value, dt.datetime):
        raise ValueError("expected a date (YYYY-MM-DD), not a date-time")
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str) and len(value) == 10 and value[4] == value[7] == "-":
        return value
    raise ValueError("expected a date as YYYY-MM-DD")


IsoDate = Annotated[dt.date, BeforeValidator(_iso_date)]

NodeId = Annotated[str, StringConstraints(pattern=r"^n[1-9][0-9]*$")]
Title = Annotated[str, AfterValidator(_not_blank)]

_FROZEN = ConfigDict(frozen=True, extra="forbid")


class Effort(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TimingNone(BaseModel):
    model_config = _FROZEN
    kind: Literal["none"] = "none"


class TimingDeadline(BaseModel):
    model_config = _FROZEN
    kind: Literal["deadline"] = "deadline"
    date: IsoDate


class TimingCadence(BaseModel):
    model_config = _FROZEN
    kind: Literal["cadence"] = "cadence"
    text: Annotated[str, AfterValidator(_not_blank)]


Timing = Annotated[TimingNone | TimingDeadline | TimingCadence, Field(discriminator="kind")]


class NewNode(BaseModel):
    """A node as created by an operation: every field except `completed`."""

    model_config = _FROZEN
    id: NodeId
    parent_id: NodeId | None = None
    title: Title
    description: str = ""
    done_when: str = ""
    relevance: str = ""
    effort: Effort = Effort.MEDIUM
    timing: Timing = TimingNone()
    depends_on: tuple[NodeId, ...] = ()


class Node(NewNode):
    completed: StrictBool = False


class Role(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"


class ChatMessage(BaseModel):
    model_config = _FROZEN
    role: Role
    content: str
    created_at: AwareDatetime


class Project(BaseModel):
    """Aggregate root. Structural invariants are checked by `check_invariants`."""

    model_config = _FROZEN
    id: UUID
    title: Title
    goal: str = ""
    context: str = ""
    nodes: tuple[Node, ...] = ()
    next_node_seq: Annotated[int, Field(ge=1)] = 1
    revision: Annotated[int, Field(ge=0)] = 0
    created_at: AwareDatetime
    updated_at: AwareDatetime
    chat: tuple[ChatMessage, ...] = ()

    def node(self, node_id: str) -> Node:
        for n in self.nodes:
            if n.id == node_id:
                return n
        raise DomainError(ErrorCode.UNKNOWN_NODE, f"node {node_id} does not exist")

    def children_of(self, parent_id: str | None) -> list[Node]:
        return [n for n in self.nodes if n.parent_id == parent_id]


def new_project(title: str, now: dt.datetime) -> Project:
    try:
        return Project(id=uuid4(), title=title, created_at=now, updated_at=now)
    except ValidationError as e:
        raise DomainError(ErrorCode.INVALID_VALUE, f"title: {e.errors()[0]['msg']}") from e
