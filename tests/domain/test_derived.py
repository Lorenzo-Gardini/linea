from planner.domain.derived import NodeKind, Progress, Status, is_complete, kind, progress, status
from tests.builders import node, project


def test_kind():
    p = project(node("n1"), node("n2", "n1"), node("n3"))
    assert kind(p, "n1") is NodeKind.COMPOSITE
    assert kind(p, "n2") is NodeKind.ACTIVITY
    assert kind(p, "n3") is NodeKind.ACTIVITY


def test_composite_complete_only_when_all_children_complete():
    p = project(node("n1"), node("n2", "n1", completed=True), node("n3", "n1"))
    assert not is_complete(p, "n1")
    p2 = project(node("n1"), node("n2", "n1", completed=True), node("n3", "n1", completed=True))
    assert is_complete(p2, "n1")


def test_status_ready_waiting_completed():
    p = project(node("n1", completed=True), node("n2", deps=["n1"]), node("n3", deps=["n2"]))
    assert [status(p, i) for i in ("n1", "n2", "n3")] == [
        Status.COMPLETED,
        Status.READY,
        Status.WAITING,
    ]


def test_child_of_waiting_composite_is_waiting_even_without_own_deps():
    p = project(node("n1"), node("n2", deps=["n1"]), node("n3", "n2"))
    assert status(p, "n3") is Status.WAITING


def test_child_ready_when_parent_predecessors_complete_and_own_deps_complete():
    p = project(
        node("n1", completed=True),
        node("n2", deps=["n1"]),
        node("n3", "n2", completed=True),
        node("n4", "n2", deps=["n3"]),
    )
    assert status(p, "n4") is Status.READY


def test_dependency_on_composite_uses_derived_completion():
    p = project(node("n1"), node("n2", "n1", completed=True), node("n3", deps=["n1"]))
    assert status(p, "n3") is Status.READY


def test_progress_spec_example_fraction_counts_leaves():
    # A done (low), B composite with 10 activities 1 done, C open (medium) -> 2/12
    kids = [node(f"n{i}", "n2", completed=(i == 3)) for i in range(3, 13)]
    p = project(node("n1", completed=True, effort="low"), node("n2"), *kids, node("n13"))
    pr = progress(p)
    assert (pr.done, pr.total) == (2, 12)


def test_percent_weighted_by_effort_rounds_half_up():
    p = project(
        node("n1", completed=True, effort="low"),
        node("n2", effort="high"),
        node("n3", effort="high"),
        node("n4", effort="low"),
    )
    assert progress(p).percent == 13  # 1/8 = 12.5 %


def test_progress_of_composite_subtree():
    p = project(
        node("n1"),
        node("n2", "n1", completed=True, effort="high"),
        node("n3", "n1", effort="low"),
        node("n4"),
    )
    assert progress(p, "n1") == Progress(done=1, total=2, percent=75)


def test_progress_of_single_activity():
    p = project(node("n1", completed=True))
    assert progress(p, "n1") == Progress(done=1, total=1, percent=100)


def test_empty_project_progress():
    assert progress(project()) == Progress(done=0, total=0, percent=0)
