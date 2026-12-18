"""What the API returns: a project plus every derived value, so the frontend has no domain rules."""

from pydantic import BaseModel

from planner.application.ports import ProjectSummary
from planner.domain import (
    ChangeMarker,
    Node,
    NodeKind,
    Progress,
    Project,
    Status,
    change_markers,
    kind,
    next_ready,
    progress,
    status,
)


class NodeView(BaseModel):
    kind: NodeKind
    status: Status
    progress: Progress
    marker: ChangeMarker | None = None


class ProjectView(BaseModel):
    project: Project
    progress: Progress
    ready_count: int
    nodes: dict[str, NodeView]
    ghosts: list[Node]
    dirty: bool
    base_revision: int


def _ready_count(project: Project) -> int:
    return sum(
        1
        for n in project.nodes
        if kind(project, n.id) is NodeKind.ACTIVITY and status(project, n.id) is Status.READY
    )


def summarize(project: Project) -> ProjectSummary:
    return ProjectSummary(
        id=project.id,
        title=project.title,
        goal_excerpt=project.goal[:160],
        updated_at=project.updated_at,
        revision=project.revision,
        progress=progress(project),
        ready_count=_ready_count(project),
        next_ready_title=(nxt.title if (nxt := next_ready(project)) else None),
    )


def build_view(current: Project, saved: Project | None, base_revision: int) -> ProjectView:
    markers = change_markers(current, saved)
    nodes = {
        n.id: NodeView(
            kind=kind(current, n.id),
            status=status(current, n.id),
            progress=progress(current, n.id),
            marker=markers.get(n.id),
        )
        for n in current.nodes
    }
    ghosts = [
        n for n in (saved.nodes if saved else []) if markers.get(n.id) is ChangeMarker.DELETED
    ]
    return ProjectView(
        project=current,
        progress=progress(current),
        ready_count=_ready_count(current),
        nodes=nodes,
        ghosts=ghosts,
        dirty=saved is None or current != saved,
        base_revision=base_revision,
    )
