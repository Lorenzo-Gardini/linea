import pytest

from planner.domain.errors import DomainError, ErrorCode
from planner.domain.model import Effort
from planner.domain.operations import (
    AddDependency,
    NodeChanges,
    Origin,
    ProjectChanges,
    RemoveDependency,
    SetCompleted,
    UpdateNode,
    UpdateProject,
    apply_change_set,
    parse_operations,
)
from tests.builders import add, node, project


def test_add_node_assigns_and_bumps_sequence():
    p = apply_change_set(project(node("n1")), [add("n2"), add("n3")], Origin.LLM)
    assert [n.id for n in p.nodes] == ["n1", "n2", "n3"]
    assert p.next_node_seq == 4


def test_add_node_reusing_deleted_id_rejected():
    p = project(node("n1"), next_node_seq=9)
    with pytest.raises(DomainError) as e:
        apply_change_set(p, [add("n3")], Origin.LLM)
    assert e.value.code is ErrorCode.ID_SEQUENCE
    assert e.value.op_index == 0


def test_add_node_duplicate_id_in_same_set_rejected():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(), [add("n1"), add("n1")], Origin.LLM)
    assert e.value.code in (ErrorCode.DUPLICATE_ID, ErrorCode.ID_SEQUENCE)
    assert e.value.op_index == 1


def test_later_op_can_reference_node_added_earlier_in_same_set():
    ops = [add("n2"), AddDependency(op="add_dependency", id="n2", depends_on="n1")]
    p = apply_change_set(project(node("n1")), ops, Origin.LLM)
    assert p.node("n2").depends_on == ("n1",)


def test_adding_child_promotes_completed_activity_and_resets_completion():
    p = apply_change_set(project(node("n1", completed=True)), [add("n2", "n1")], Origin.LLM)
    assert p.node("n1").completed is False


def test_update_node_changes_only_given_fields_and_keeps_completion():
    p0 = project(node("n1", completed=True, description="old", effort="low"))
    op = UpdateNode(op="update_node", id="n1", changes=NodeChanges(description="new"))
    n = apply_change_set(p0, [op], Origin.LLM).node("n1")
    assert (n.description, n.effort, n.completed) == ("new", Effort.LOW, True)


def test_update_project_fields():
    op = UpdateProject(op="update_project", changes=ProjectChanges(context="Beginner"))
    p = apply_change_set(project(goal="Run"), [op], Origin.LLM)
    assert (p.context, p.goal) == ("Beginner", "Run")


def test_set_completed_forbidden_for_llm():
    op = SetCompleted(op="set_completed", id="n1", completed=True)
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1")), [op], Origin.LLM)
    assert e.value.code is ErrorCode.FORBIDDEN_ORIGIN
    assert e.value.op_index == 0


def test_set_completed_on_composite_rejected():
    op = SetCompleted(op="set_completed", id="n1", completed=True)
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1"), node("n2", "n1")), [op], Origin.USER)
    assert e.value.code is ErrorCode.NOT_ACTIVITY


def test_set_completed_by_user():
    op = SetCompleted(op="set_completed", id="n1", completed=True)
    assert apply_change_set(project(node("n1")), [op], Origin.USER).node("n1").completed


def test_add_dependency_creating_cycle_rejects_whole_set():
    p0 = project(node("n1"), node("n2", deps=["n1"]))
    ops = [add("n3"), AddDependency(op="add_dependency", id="n1", depends_on="n2")]
    with pytest.raises(DomainError) as e:
        apply_change_set(p0, ops, Origin.LLM)
    assert e.value.code is ErrorCode.CYCLE


def test_remove_dependency():
    op = RemoveDependency(op="remove_dependency", id="n2", depends_on="n1")
    p = apply_change_set(project(node("n1"), node("n2", deps=["n1"])), [op], Origin.USER)
    assert p.node("n2").depends_on == ()


def test_remove_absent_dependency_rejected():
    op = RemoveDependency(op="remove_dependency", id="n2", depends_on="n1")
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1"), node("n2")), [op], Origin.USER)
    assert e.value.code is ErrorCode.DEPENDENCY_ABSENT


def test_failed_change_set_leaves_input_untouched():
    p0 = project(node("n1"), node("n2"))
    before = p0.model_dump()
    ops = [
        add("n3"),
        UpdateNode(op="update_node", id="n1", changes=NodeChanges(title="X")),
        UpdateNode(op="update_node", id="n9", changes=NodeChanges(title="Y")),
    ]
    with pytest.raises(DomainError) as e:
        apply_change_set(p0, ops, Origin.LLM)
    assert e.value.op_index == 2
    assert p0.model_dump() == before


@pytest.mark.parametrize(
    "raw",
    [
        {
            "op": "update_node",
            "id": "n1",
            "changes": {"timing": {"kind": "deadline", "date": "2027-02-30"}},
        },
        {"op": "update_node", "id": "n1", "changes": {"timing": {"kind": "cadence", "text": ""}}},
        {"op": "update_node", "id": "n1", "changes": {"effort": "huge"}},
        {"op": "update_node", "id": "n1", "changes": {"title": "   "}},
        {"op": "explode"},
    ],
)
def test_parse_operations_invalid_value_is_domain_error(raw):
    with pytest.raises(DomainError) as e:
        parse_operations([{"op": "delete_node", "id": "n1"}, raw])
    assert e.value.code is ErrorCode.INVALID_VALUE
    assert e.value.op_index == 1


def test_parse_operations_roundtrip():
    ops = parse_operations([{"op": "add_dependency", "id": "n2", "depends_on": "n1"}])
    assert ops == [AddDependency(op="add_dependency", id="n2", depends_on="n1")]


def test_llm_add_node_needs_done_when():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(), [add("n1", done_when="  ")], Origin.LLM)
    assert e.value.code is ErrorCode.INVALID_VALUE
    assert e.value.op_index == 0
    apply_change_set(project(), [add("n1")], Origin.USER)  # the user may fill it later
