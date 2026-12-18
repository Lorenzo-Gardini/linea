from planner.adapters.drafts_memory import InMemoryDraftStore
from planner.application.ports import Draft
from planner.application.views import build_view
from planner.domain import ChangeMarker, Progress, Status
from tests.builders import node, project


def test_view_of_saved_project_is_clean():
    p = project(node("n1", completed=True), node("n2", deps=["n1"]))
    v = build_view(p, p, 1)
    assert v.dirty is False
    assert v.nodes["n2"].status is Status.READY
    assert v.nodes["n1"].marker is None
    assert v.progress == Progress(done=1, total=2, percent=50)
    assert v.ready_count == 1


def test_never_saved_project_is_dirty_without_markers():
    v = build_view(project(node("n1")), None, 0)
    assert v.dirty is True
    assert v.nodes["n1"].marker is None
    assert v.ghosts == []


def test_markers_and_ghosts():
    saved = project(node("n1"), node("n2"), node("n3", "n2"))
    current = project(node("n1", title="Changed"), node("n4"), next_node_seq=5)
    v = build_view(current, saved, 3)
    assert v.nodes["n1"].marker is ChangeMarker.MODIFIED
    assert v.nodes["n4"].marker is ChangeMarker.ADDED
    assert [g.id for g in v.ghosts] == ["n2"]
    assert v.base_revision == 3


def test_composite_node_view_has_subtree_progress():
    p = project(node("n1"), node("n2", "n1", completed=True), node("n3", "n1"))
    assert build_view(p, p, 1).nodes["n1"].progress == Progress(done=1, total=2, percent=50)


def test_in_memory_draft_store():
    store = InMemoryDraftStore()
    d = Draft(project(), 0)
    store.put(d)
    assert store.get(d.project.id) is d
    store.drop(d.project.id)
    assert store.get(d.project.id) is None
    store.put(d)
    store.clear()
    assert store.get(d.project.id) is None


def test_summary_has_next_ready_title():
    from planner.application.views import summarize

    p = project(node("n1", title="Buy shoes"), node("n2", deps=["n1"], title="First run"))
    assert summarize(p).next_ready_title == "Buy shoes"
    assert summarize(project()).next_ready_title is None
