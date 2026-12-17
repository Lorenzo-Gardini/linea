import json
from uuid import uuid4

import pytest

from planner.adapters.storage_json import JsonProjectRepository
from planner.application.ports import ProjectNotFound, RevisionConflict, UnreadableProject
from tests.builders import node, project


def test_save_new_then_get(tmp_path):
    repo = JsonProjectRepository(tmp_path / "p")
    saved = repo.save(project(node("n1")), expected_revision=0)
    assert saved.revision == 1
    assert repo.get(saved.id) == saved


def test_get_missing_returns_none(tmp_path):
    assert JsonProjectRepository(tmp_path).get(uuid4()) is None


def test_save_with_stale_revision_conflicts(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(), 0)
    repo.save(p, 1)
    with pytest.raises(RevisionConflict) as e:
        repo.save(p, 1)
    assert (e.value.expected, e.value.actual) == (1, 2)


def test_forced_save_overwrites_and_bumps_past_disk(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(), 0)
    repo.save(p, 1)
    assert repo.save(p, expected_revision=None).revision == 3


def test_unreadable_file_is_reported_and_untouched(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(node("n1"), node("n2")), 0)
    f = tmp_path / f"{p.id}.json"
    data = json.loads(f.read_text())
    data["nodes"][0]["depends_on"] = ["n2"]
    data["nodes"][1]["depends_on"] = ["n1"]
    f.write_text(json.dumps(data))
    before = f.read_bytes()
    with pytest.raises(UnreadableProject) as e:
        repo.get(p.id)
    assert "cycle" in e.value.reason
    with pytest.raises(UnreadableProject):
        repo.save(p, 1)
    assert f.read_bytes() == before


def test_trash_moves_file(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(), 0)
    repo.trash(p.id)
    assert repo.get(p.id) is None
    assert (tmp_path / ".trash" / f"{p.id}.json").exists()


def test_trash_twice_keeps_both_copies(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(), 0)
    repo.trash(p.id)
    repo.save(p.model_copy(update={"revision": 0}), 0)
    repo.trash(p.id)
    assert len(list((tmp_path / ".trash").iterdir())) == 2


def test_trash_missing_raises(tmp_path):
    with pytest.raises(ProjectNotFound):
        JsonProjectRepository(tmp_path).trash(uuid4())
