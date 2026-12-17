"""Values computed from a project, never stored (spec 03 § Derived values)."""

from collections.abc import Mapping
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from planner.domain.model import Effort, Node, Project


class NodeKind(StrEnum):
    ACTIVITY = "activity"
    COMPOSITE = "composite"


class Status(StrEnum):
    READY = "ready"
    WAITING = "waiting"
    COMPLETED = "completed"


class Progress(BaseModel):
    model_config = ConfigDict(frozen=True)
    done: int
    total: int
    percent: int


EFFORT_WEIGHT: Mapping[Effort, int] = {Effort.LOW: 1, Effort.MEDIUM: 2, Effort.HIGH: 3}


def kind(project: Project, node_id: str) -> NodeKind:
    project.node(node_id)  # raises for unknown ids
    return NodeKind.COMPOSITE if project.children_of(node_id) else NodeKind.ACTIVITY


def is_complete(project: Project, node_id: str) -> bool:
    children = project.children_of(node_id)
    if children:
        return all(is_complete(project, c.id) for c in children)
    return project.node(node_id).completed


def status(project: Project, node_id: str) -> Status:
    if is_complete(project, node_id):
        return Status.COMPLETED
    n = project.node(node_id)
    blockers = list(n.depends_on)
    if n.parent_id is not None:
        blockers += project.node(n.parent_id).depends_on
    if all(is_complete(project, b) for b in blockers):
        return Status.READY
    return Status.WAITING


def progress(project: Project, root: str | None = None) -> Progress:
    leaves = _leaves(project, root)
    done = [n for n in leaves if n.completed]
    total_w = sum(EFFORT_WEIGHT[n.effort] for n in leaves)
    done_w = sum(EFFORT_WEIGHT[n.effort] for n in done)
    percent = int(100 * done_w / total_w + 0.5) if total_w else 0  # round half up
    return Progress(done=len(done), total=len(leaves), percent=percent)


def _leaves(project: Project, root: str | None) -> list[Node]:
    parents = {n.parent_id for n in project.nodes}
    if root is None:
        return [n for n in project.nodes if n.id not in parents]
    if root not in parents:
        return [project.node(root)]
    return project.children_of(root)  # two levels max: children of a composite are leaves


class ChangeMarker(StrEnum):
    ADDED = "added"
    MODIFIED = "modified"
    DELETED = "deleted"


def change_markers(draft: Project, saved: Project | None) -> dict[str, ChangeMarker]:
    """Unsaved differences per node. Completion changes are not modifications."""
    if saved is None:
        return {}
    before = {n.id: n for n in saved.nodes}
    after = {n.id: n for n in draft.nodes}
    markers: dict[str, ChangeMarker] = {}
    for node_id, n in after.items():
        old = before.get(node_id)
        if old is None:
            markers[node_id] = ChangeMarker.ADDED
        elif old.model_dump(exclude={"completed"}) != n.model_dump(exclude={"completed"}):
            markers[node_id] = ChangeMarker.MODIFIED
    deleted = before.keys() - after.keys()
    for node_id in deleted:
        if before[node_id].parent_id not in deleted:  # only the parent's ghost is shown
            markers[node_id] = ChangeMarker.DELETED
    return markers
