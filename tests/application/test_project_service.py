from datetime import UTC, datetime

import pytest

from planner.adapters.drafts_memory import InMemoryDraftStore
from planner.adapters.storage_json import JsonProjectRepository
from planner.application.ports import Draft, ProjectNotFound, RevisionConflict
from planner.application.projects import ProjectService
from planner.domain import ChangeMarker, ChatMessage, DomainError, Status

T1 = datetime(2026, 12, 18, 10, 0, tzinfo=UTC)
ADD_N1 = {"op": "add_node", "node": {"id": "n1", "title": "A"}}


@pytest.fixture
def drafts():
    return InMemoryDraftStore()


@pytest.fixture
def svc(tmp_path, drafts):
    return ProjectService(JsonProjectRepository(tmp_path), drafts, lambda: T1)


def rename(title):
    return [{"op": "update_project", "changes": {"title": title}}]


def test_create_is_draft_only(svc, tmp_path):
    v = svc.create("New project")
    assert v.dirty
    assert v.base_revision == 0
    assert list(tmp_path.glob("*.json")) == []


def test_change_then_save_writes_and_cleans(svc):
    pid = svc.create("P").project.id
    v = svc.apply_changes(pid, [ADD_N1])
    assert v.nodes["n1"].marker is None
    assert v.dirty
    saved = svc.save(pid)
    assert saved.dirty is False
    assert saved.project.revision == 1
    assert saved.project.updated_at == T1
    assert [s.id for s in svc.list()] == [pid]


def test_markers_after_first_save(svc):
    pid = svc.create("P").project.id
    svc.save(pid)
    v = svc.apply_changes(pid, [ADD_N1])
    assert v.nodes["n1"].marker is ChangeMarker.ADDED


def test_invalid_change_keeps_draft(svc):
    pid = svc.create("P").project.id
    with pytest.raises(DomainError):
        svc.apply_changes(pid, [{"op": "delete_node", "id": "n9"}])
    assert svc.view(pid).project.nodes == []


def test_user_can_complete(svc):
    pid = svc.create("P").project.id
    svc.apply_changes(pid, [ADD_N1])
    v = svc.apply_changes(pid, [{"op": "set_completed", "id": "n1", "completed": True}])
    assert v.nodes["n1"].status is Status.COMPLETED


def test_conflict_keeps_draft_and_force_overwrites(svc, tmp_path):
    pid = svc.create("P").project.id
    svc.save(pid)
    svc.apply_changes(pid, rename("Mine"))  # draft based on revision 1
    other = ProjectService(JsonProjectRepository(tmp_path), InMemoryDraftStore(), lambda: T1)
    other.apply_changes(pid, rename("Other"))
    other.save(pid)  # revision 2 on disk
    with pytest.raises(RevisionConflict):
        svc.save(pid)
    assert svc.view(pid).project.title == "Mine"
    assert svc.save(pid, force=True).project.title == "Mine"


def test_save_after_trash_elsewhere_is_conflict(svc, tmp_path):
    pid = svc.create("P").project.id
    svc.save(pid)
    svc.apply_changes(pid, rename("X"))
    JsonProjectRepository(tmp_path).trash(pid)
    with pytest.raises(RevisionConflict):
        svc.save(pid)


def test_discard_keeps_chat_and_reverts_plan(svc, drafts):
    pid = svc.create("P").project.id
    svc.save(pid)
    svc.apply_changes(pid, rename("X"))
    d = drafts.get(pid)
    msg = ChatMessage(role="user", content="hi", created_at=T1)
    drafts.put(Draft(d.project.model_copy(update={"chat": [msg]}), d.base_revision))
    v = svc.discard(pid)
    assert v.project.title == "P"
    assert v.project.chat == [msg]
    assert v.dirty


def test_discard_without_chat_changes_drops_draft(svc):
    pid = svc.create("P").project.id
    svc.save(pid)
    svc.apply_changes(pid, rename("X"))
    assert svc.discard(pid).dirty is False


def test_discard_never_saved_abandons(svc):
    pid = svc.create("P").project.id
    assert svc.discard(pid) is None
    with pytest.raises(ProjectNotFound):
        svc.view(pid)


def test_save_without_draft_is_noop(svc):
    pid = svc.create("P").project.id
    svc.save(pid)
    assert svc.save(pid).project.revision == 1


def test_trash(svc):
    pid = svc.create("P").project.id
    svc.save(pid)
    svc.trash(pid)
    assert svc.list() == []
    with pytest.raises(ProjectNotFound):
        svc.trash(pid)


def test_trash_never_saved_draft(svc):
    pid = svc.create("P").project.id
    svc.trash(pid)
    with pytest.raises(ProjectNotFound):
        svc.view(pid)
