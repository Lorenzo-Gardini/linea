"""Each operation checks its own references, so errors point at the failing operation."""

import pytest

from planner.domain.errors import DomainError, ErrorCode
from planner.domain.operations import (
    AddDependency,
    Origin,
    ProjectChanges,
    UpdateProject,
    apply_change_set,
)
from tests.builders import add, node, project


@pytest.mark.parametrize(
    ("ops", "code"),
    [
        ([add("n3"), add("n4", depends_on=["n77"])], ErrorCode.UNKNOWN_NODE),
        ([add("n3"), add("n4", depends_on=["n2"])], ErrorCode.NOT_SIBLING),
        ([add("n3"), add("n4", depends_on=["n4"])], ErrorCode.SELF_DEPENDENCY),
        ([add("n3"), add("n4", depends_on=["n3", "n3"])], ErrorCode.DUPLICATE_DEPENDENCY),
        ([add("n3"), add("n4", "n2")], ErrorCode.DEPTH_EXCEEDED),
        ([add("n3"), add("n4", "n9")], ErrorCode.UNKNOWN_NODE),
        (
            [add("n3"), AddDependency(op="add_dependency", id="n3", depends_on="n2")],
            ErrorCode.NOT_SIBLING,
        ),
        (
            [add("n3"), AddDependency(op="add_dependency", id="n3", depends_on="n3")],
            ErrorCode.SELF_DEPENDENCY,
        ),
    ],
)
def test_reference_errors_carry_op_index(ops, code):
    p0 = project(node("n1"), node("n2", "n1"))
    with pytest.raises(DomainError) as e:
        apply_change_set(p0, ops, Origin.LLM)
    assert e.value.code is code
    assert e.value.op_index == 1


def test_forward_reference_to_node_added_later_is_rejected():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(), [add("n1", depends_on=["n2"]), add("n2")], Origin.LLM)
    assert e.value.code is ErrorCode.UNKNOWN_NODE
    assert e.value.op_index == 0


@pytest.mark.parametrize("field", ["title", "goal", "context"])
def test_update_project_null_field_rejected_with_op_index(field):
    op = UpdateProject.model_validate({"op": "update_project", "changes": {field: None}})
    with pytest.raises(DomainError) as e:
        apply_change_set(project(), [add("n1"), op], Origin.LLM)
    assert e.value.code is ErrorCode.INVALID_VALUE
    assert e.value.op_index == 1


def test_update_project_still_works():
    op = UpdateProject(op="update_project", changes=ProjectChanges(title="New"))
    assert apply_change_set(project(), [op], Origin.USER).title == "New"


def test_unknown_operation_object_is_not_silently_ignored():
    with pytest.raises(AssertionError):
        apply_change_set(project(node("n1")), [{"op": "delete_node", "id": "n1"}], Origin.USER)  # type: ignore[list-item]
