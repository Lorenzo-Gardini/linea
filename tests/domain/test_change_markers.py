from planner.domain.derived import ChangeMarker, change_markers
from tests.builders import node, project


def test_never_saved_project_has_no_markers():
    assert change_markers(project(node("n1")), None) == {}


def test_added_modified_deleted():
    saved = project(node("n1"), node("n2"), node("n3"))
    draft = project(node("n1", description="changed"), node("n3"), node("n4"))
    assert change_markers(draft, saved) == {
        "n1": ChangeMarker.MODIFIED,
        "n2": ChangeMarker.DELETED,
        "n4": ChangeMarker.ADDED,
    }


def test_completion_change_is_not_a_modification():
    assert change_markers(project(node("n1", completed=True)), project(node("n1"))) == {}


def test_moved_node_is_modified():
    saved = project(node("n1"), node("n2"))
    draft = project(node("n1"), node("n2", "n1"))
    assert change_markers(draft, saved) == {"n2": ChangeMarker.MODIFIED}


def test_deleted_children_of_deleted_parent_are_not_listed():
    saved = project(node("n1"), node("n2", "n1"), node("n3"))
    assert change_markers(project(node("n3")), saved) == {"n1": ChangeMarker.DELETED}


def test_public_api_exports():
    import planner.domain as d

    for name in (
        "Project",
        "apply_change_set",
        "parse_operations",
        "progress",
        "status",
        "change_markers",
        "LLM_OPERATIONS",
    ):
        assert hasattr(d, name)
