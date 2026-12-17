import pytest

from planner.domain.errors import DomainError, ErrorCode
from planner.domain.invariants import check_invariants
from tests.builders import node, project


@pytest.mark.parametrize(
    ("proj", "code"),
    [
        (project(node("n1"), node("n1")), ErrorCode.DUPLICATE_ID),  # I1
        (project(node("n1"), node("n5"), next_node_seq=5), ErrorCode.ID_SEQUENCE),  # I1
        (project(node("n2", "n9")), ErrorCode.UNKNOWN_NODE),  # I2
        (project(node("n1"), node("n2", "n1"), node("n3", "n2")), ErrorCode.DEPTH_EXCEEDED),  # I2
        (project(node("n1"), node("n2", deps=["n9"])), ErrorCode.UNKNOWN_NODE),  # I3
        (project(node("n1"), node("n2", "n1"), node("n3", deps=["n2"])), ErrorCode.NOT_SIBLING),
        (project(node("n1", deps=["n1"])), ErrorCode.SELF_DEPENDENCY),  # I3
        (project(node("n1"), node("n2", deps=["n1", "n1"])), ErrorCode.DUPLICATE_DEPENDENCY),
        (
            project(node("n1", deps=["n3"]), node("n2", deps=["n1"]), node("n3", deps=["n2"])),
            ErrorCode.CYCLE,
        ),  # I4
        (project(node("n1", completed=True), node("n2", "n1")), ErrorCode.COMPOSITE_COMPLETED),
    ],
)
def test_invariant_violation(proj, code):
    with pytest.raises(DomainError) as e:
        check_invariants(proj)
    assert e.value.code is code
    assert e.value.op_index is None


def test_valid_two_level_project_passes():
    check_invariants(
        project(
            node("n1", completed=True),
            node("n2", deps=["n1"]),
            node("n3", "n2"),
            node("n4", "n2", deps=["n3"]),
            node("n5", deps=["n2"]),
        )
    )


def test_cycle_inside_composite_detected():
    with pytest.raises(DomainError) as e:
        check_invariants(
            project(node("n1"), node("n2", "n1", deps=["n3"]), node("n3", "n1", deps=["n2"]))
        )
    assert e.value.code is ErrorCode.CYCLE
