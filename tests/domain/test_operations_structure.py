import pytest

from planner.domain.derived import NodeKind, kind
from planner.domain.errors import DomainError, ErrorCode
from planner.domain.operations import DeleteNode, MoveNode, Origin, apply_change_set
from tests.builders import add, node, project


def move(id, parent):
    return MoveNode(op="move_node", id=id, parent_id=parent)


def delete(id):
    return DeleteNode(op="delete_node", id=id)


def test_move_removes_dependencies_with_former_siblings_both_directions():
    p0 = project(node("n1"), node("n2", deps=["n1"]), node("n3", deps=["n2"]), node("n4"))
    p = apply_change_set(p0, [move("n2", "n4")], Origin.LLM)
    assert p.node("n2").parent_id == "n4"
    assert p.node("n2").depends_on == ()
    assert p.node("n3").depends_on == ()


def test_move_preserves_completion_and_promotes_target():
    p0 = project(node("n1", completed=True), node("n2", completed=True))
    p = apply_change_set(p0, [move("n1", "n2")], Origin.LLM)
    assert p.node("n1").completed is True
    assert p.node("n2").completed is False


def test_move_to_top_level_and_former_parent_demoted():
    p0 = project(node("n1"), node("n2", "n1", completed=True))
    p = apply_change_set(p0, [move("n2", None)], Origin.LLM)
    assert p.node("n2").parent_id is None
    assert kind(p, "n1") is NodeKind.ACTIVITY
    assert p.node("n1").completed is False


def test_move_composite_under_node_rejected():
    p0 = project(node("n1"), node("n2", "n1"), node("n3"))
    with pytest.raises(DomainError) as e:
        apply_change_set(p0, [move("n1", "n3")], Origin.LLM)
    assert e.value.code is ErrorCode.DEPTH_EXCEEDED


def test_move_under_inner_node_rejected():
    p0 = project(node("n1"), node("n2", "n1"), node("n3"))
    with pytest.raises(DomainError) as e:
        apply_change_set(p0, [move("n3", "n2")], Origin.LLM)
    assert e.value.code is ErrorCode.DEPTH_EXCEEDED


def test_move_under_itself_rejected():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1")), [move("n1", "n1")], Origin.LLM)
    assert e.value.code is ErrorCode.DEPTH_EXCEEDED


def test_move_to_unknown_parent_rejected():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1")), [move("n1", "n7")], Origin.LLM)
    assert e.value.code is ErrorCode.UNKNOWN_NODE


def test_move_to_same_parent_keeps_dependencies():
    p0 = project(node("n1"), node("n2", "n1"), node("n3", "n1", deps=["n2"]))
    p = apply_change_set(p0, [move("n3", "n1")], Origin.LLM)
    assert p.node("n3").depends_on == ("n2",)


def test_delete_composite_cascades_and_cleans_dependencies():
    p0 = project(node("n1"), node("n2", "n1"), node("n3", "n1"), node("n4", deps=["n1"]))
    p = apply_change_set(p0, [delete("n1")], Origin.LLM)
    assert [n.id for n in p.nodes] == ["n4"]
    assert p.node("n4").depends_on == ()
    assert p.next_node_seq == p0.next_node_seq


def test_delete_last_child_demotes_parent():
    p0 = project(node("n1"), node("n2", "n1", completed=True))
    p = apply_change_set(p0, [delete("n2")], Origin.USER)
    assert kind(p, "n1") is NodeKind.ACTIVITY
    assert p.node("n1").completed is False


def test_delete_unknown_node_rejected():
    with pytest.raises(DomainError) as e:
        apply_change_set(project(node("n1")), [delete("n5")], Origin.LLM)
    assert e.value.code is ErrorCode.UNKNOWN_NODE


def test_untouched_nodes_keep_completion_after_restructuring():
    p0 = project(
        node("n1", completed=True),
        node("n2", completed=True),
        node("n3"),
        node("n4", "n3", completed=True),
    )
    p = apply_change_set(p0, [delete("n2"), add("n9", "n3"), move("n1", "n3")], Origin.LLM)
    assert p.node("n4").completed is True
    assert p.node("n1").completed is True
