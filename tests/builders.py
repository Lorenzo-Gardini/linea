"""Small builders for hand-written test projects. They never check structural invariants."""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from planner.domain.model import Node, Project

PROJECT_ID = UUID("00000000-0000-4000-8000-000000000001")
T0 = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)


def node(
    id: str,
    parent: str | None = None,
    *,
    deps: Sequence[str] = (),
    completed: bool = False,
    effort: str = "medium",
    title: str | None = None,
    **fields: Any,
) -> Node:
    return Node.model_validate(
        {
            "id": id,
            "parent_id": parent,
            "title": f"Task {id}" if title is None else title,
            "depends_on": list(deps),
            "completed": completed,
            "effort": effort,
            **fields,
        }
    )


def project(*nodes: Node, next_node_seq: int | None = None, **fields: Any) -> Project:
    if next_node_seq is None:
        next_node_seq = max((int(n.id[1:]) for n in nodes), default=0) + 1
    return Project.model_validate(
        {
            "id": PROJECT_ID,
            "title": "Test project",
            "created_at": T0,
            "updated_at": T0,
            **fields,
            "nodes": list(nodes),
            "next_node_seq": next_node_seq,
        }
    )


def add(id: str, parent: str | None = None, **fields: Any) -> Any:
    """An `add_node` operation (import kept local so model tests do not need operations)."""
    from planner.domain.model import NewNode
    from planner.domain.operations import AddNode

    title = fields.pop("title", f"T {id}")
    fields.setdefault("done_when", f"{id} done")  # required when the origin is the LLM
    return AddNode(op="add_node", node=NewNode(id=id, parent_id=parent, title=title, **fields))
