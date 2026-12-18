from collections.abc import Sequence

from planner.domain.errors import DomainError, ErrorCode
from planner.domain.model import Node, Project


def check_invariants(project: Project) -> None:
    """Raise the first violation of structural invariants I1-I5 (field rules I6-I7 are
    enforced by the models themselves)."""
    by_id: dict[str, Node] = {}
    for n in project.nodes:
        if n.id in by_id:
            raise DomainError(ErrorCode.DUPLICATE_ID, f"node id {n.id} is used twice")
        if int(n.id[1:]) >= project.next_node_seq:
            raise DomainError(
                ErrorCode.ID_SEQUENCE,
                f"node id {n.id} is not below next_node_seq {project.next_node_seq}",
            )
        by_id[n.id] = n

    parents_with_children = set()
    for n in project.nodes:
        if n.parent_id is None:
            continue
        parent = by_id.get(n.parent_id)
        if parent is None:
            raise DomainError(ErrorCode.UNKNOWN_NODE, f"parent {n.parent_id} of {n.id} not found")
        if parent.parent_id is not None:
            raise DomainError(
                ErrorCode.DEPTH_EXCEEDED, f"{n.id} would be a third level under {parent.id}"
            )
        parents_with_children.add(parent.id)

    for n in project.nodes:
        if n.completed and n.id in parents_with_children:
            raise DomainError(
                ErrorCode.COMPOSITE_COMPLETED, f"composite {n.id} is marked completed"
            )
        seen: set[str] = set()
        for dep in n.depends_on:
            if dep == n.id:
                raise DomainError(ErrorCode.SELF_DEPENDENCY, f"{n.id} depends on itself")
            if dep in seen:
                raise DomainError(ErrorCode.DUPLICATE_DEPENDENCY, f"{n.id} lists {dep} twice")
            seen.add(dep)
            pred = by_id.get(dep)
            if pred is None:
                raise DomainError(ErrorCode.UNKNOWN_NODE, f"{n.id} depends on unknown {dep}")
            if pred.parent_id != n.parent_id:
                raise DomainError(ErrorCode.NOT_SIBLING, f"{n.id} and {dep} are not siblings")

    _check_acyclic(project.nodes)


def _check_acyclic(nodes: Sequence[Node]) -> None:
    # Dependencies are sibling-only (checked above), so one DFS over all nodes covers every level.
    deps = {n.id: n.depends_on for n in nodes}
    done: set[str] = set()
    for start in deps:
        if start in done:
            continue
        path: list[str] = []
        on_path: set[str] = set()
        stack: list[tuple[str, int]] = [(start, 0)]
        while stack:
            current, i = stack.pop()
            if i == 0:
                path.append(current)
                on_path.add(current)
            if i < len(deps[current]):
                stack.append((current, i + 1))
                nxt = deps[current][i]
                if nxt in on_path:
                    cycle = [*path[path.index(nxt) :], nxt]
                    raise DomainError(ErrorCode.CYCLE, "dependency cycle: " + " -> ".join(cycle))
                if nxt not in done:
                    stack.append((nxt, 0))
            else:
                path.pop()
                on_path.discard(current)
                done.add(current)
