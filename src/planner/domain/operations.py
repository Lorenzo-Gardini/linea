"""Change sets: ordered operations applied all-or-nothing (spec 03 § Operations)."""

from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from planner.domain.errors import DomainError, ErrorCode
from planner.domain.invariants import check_invariants
from planner.domain.model import Effort, NewNode, Node, NodeId, Project, Timing, Title

_FROZEN = ConfigDict(frozen=True, extra="forbid")


class Origin(StrEnum):
    USER = "user"
    LLM = "llm"


class NodeChanges(BaseModel):
    """Only the fields explicitly set are applied."""

    model_config = _FROZEN
    title: Title | None = None
    description: str | None = None
    done_when: str | None = None
    relevance: str | None = None
    effort: Effort | None = None
    timing: Timing | None = None


class ProjectChanges(BaseModel):
    model_config = _FROZEN
    title: Title | None = None
    goal: str | None = None
    context: str | None = None


class AddNode(BaseModel):
    model_config = _FROZEN
    op: Literal["add_node"]
    node: NewNode


class UpdateNode(BaseModel):
    model_config = _FROZEN
    op: Literal["update_node"]
    id: NodeId
    changes: NodeChanges


class MoveNode(BaseModel):
    model_config = _FROZEN
    op: Literal["move_node"]
    id: NodeId
    parent_id: NodeId | None


class DeleteNode(BaseModel):
    model_config = _FROZEN
    op: Literal["delete_node"]
    id: NodeId


class AddDependency(BaseModel):
    model_config = _FROZEN
    op: Literal["add_dependency"]
    id: NodeId
    depends_on: NodeId


class RemoveDependency(BaseModel):
    model_config = _FROZEN
    op: Literal["remove_dependency"]
    id: NodeId
    depends_on: NodeId


class UpdateProject(BaseModel):
    model_config = _FROZEN
    op: Literal["update_project"]
    changes: ProjectChanges


class SetCompleted(BaseModel):
    model_config = _FROZEN
    op: Literal["set_completed"]
    id: NodeId
    completed: bool


Operation = Annotated[
    AddNode
    | UpdateNode
    | MoveNode
    | DeleteNode
    | AddDependency
    | RemoveDependency
    | UpdateProject
    | SetCompleted,
    Field(discriminator="op"),
]

LLM_OPERATIONS: tuple[type[BaseModel], ...] = (
    AddNode,
    UpdateNode,
    MoveNode,
    DeleteNode,
    AddDependency,
    RemoveDependency,
    UpdateProject,
)

_OPERATION_ADAPTER: TypeAdapter[Operation] = TypeAdapter(Operation)


def parse_operations(raw: Sequence[Mapping[str, Any]]) -> list[Operation]:
    ops: list[Operation] = []
    for i, item in enumerate(raw):
        try:
            ops.append(_OPERATION_ADAPTER.validate_python(item))
        except ValidationError as e:
            raise DomainError(ErrorCode.INVALID_VALUE, _describe(e), i) from e
    return ops


class _Work:
    """Mutable working copy of a project; the input project is never touched."""

    def __init__(self, project: Project) -> None:
        self.nodes: dict[str, Node] = {n.id: n for n in project.nodes}
        self.seq = project.next_node_seq
        self.fields: dict[str, Any] = {}

    def get(self, node_id: str) -> Node:
        if node_id not in self.nodes:
            raise DomainError(ErrorCode.UNKNOWN_NODE, f"node {node_id} does not exist")
        return self.nodes[node_id]

    def has_children(self, node_id: str) -> bool:
        return any(n.parent_id == node_id for n in self.nodes.values())

    def replace(self, node: Node, **changes: Any) -> None:
        # model_validate (not model_copy) so changed values are re-validated
        self.nodes[node.id] = Node.model_validate({**node.model_dump(), **changes})


def apply_change_set(project: Project, operations: Sequence[Operation], origin: Origin) -> Project:
    work = _Work(project)
    for i, op in enumerate(operations):
        try:
            _apply(work, op, origin)
        except DomainError as e:
            raise DomainError(e.code, e.message, i) from e
        except ValidationError as e:
            raise DomainError(ErrorCode.INVALID_VALUE, _describe(e), i) from e
    try:
        result = Project.model_validate(
            {
                **project.model_dump(),
                **work.fields,
                "nodes": [n.model_dump() for n in work.nodes.values()],
                "next_node_seq": work.seq,
            }
        )
    except ValidationError as e:
        raise DomainError(ErrorCode.INVALID_VALUE, _describe(e)) from e
    check_invariants(result)
    return result


def _apply(work: _Work, op: Operation, origin: Origin) -> None:
    match op:
        case AddNode(node=new):
            if new.id in work.nodes:
                raise DomainError(ErrorCode.DUPLICATE_ID, f"node id {new.id} already exists")
            number = int(new.id[1:])
            if number < work.seq:
                raise DomainError(
                    ErrorCode.ID_SEQUENCE,
                    f"new node id {new.id} must be n{work.seq} or higher",
                )
            if new.parent_id is not None:
                _promote(work, new.parent_id)
            work.nodes[new.id] = Node.model_validate({**new.model_dump(), "completed": False})
            work.seq = number + 1
        case UpdateNode(id=node_id, changes=changes):
            work.replace(work.get(node_id), **changes.model_dump(include=changes.model_fields_set))
        case UpdateProject(changes=changes):
            work.fields.update(changes.model_dump(include=changes.model_fields_set))
        case SetCompleted(id=node_id, completed=completed):
            if origin is not Origin.USER:
                raise DomainError(ErrorCode.FORBIDDEN_ORIGIN, "only the user can set completion")
            node = work.get(node_id)
            if work.has_children(node_id):
                raise DomainError(ErrorCode.NOT_ACTIVITY, f"{node_id} is a composite")
            work.replace(node, completed=completed)
        case AddDependency(id=node_id, depends_on=dep):
            node = work.get(node_id)
            work.get(dep)
            if dep in node.depends_on:
                raise DomainError(
                    ErrorCode.DUPLICATE_DEPENDENCY, f"{node_id} already depends on {dep}"
                )
            work.replace(node, depends_on=[*node.depends_on, dep])
        case RemoveDependency(id=node_id, depends_on=dep):
            node = work.get(node_id)
            if dep not in node.depends_on:
                raise DomainError(
                    ErrorCode.DEPENDENCY_ABSENT, f"{node_id} does not depend on {dep}"
                )
            work.replace(node, depends_on=[d for d in node.depends_on if d != dep])
        case MoveNode() | DeleteNode():
            raise NotImplementedError(op.op)


def _promote(work: _Work, parent_id: str) -> None:
    """A node gaining a child becomes a composite: its own completion is reset."""
    parent = work.get(parent_id)
    if parent.completed:
        work.replace(parent, completed=False)


def _describe(error: ValidationError) -> str:
    first = error.errors()[0]
    location = ".".join(str(part) for part in first["loc"])
    return f"{location}: {first['msg']}" if location else first["msg"]
