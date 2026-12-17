import json
import os
from datetime import timedelta
from uuid import uuid4

import pytest

from planner.adapters.storage_json import JsonProjectRepository
from planner.domain import Progress
from tests.builders import T0, node, project


def test_summaries_sorted_newest_first_with_progress(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    old = repo.save(project(updated_at=T0), 0)
    new = repo.save(
        project(
            node("n1", completed=True),
            node("n2", deps=["n1"]),
            id=uuid4(),
            updated_at=T0 + timedelta(days=1),
            goal="x" * 300,
        ),
        0,
    )
    s = repo.list_summaries()
    assert [x.id for x in s] == [new.id, old.id]
    assert s[0].progress == Progress(done=1, total=2, percent=50)
    assert s[0].ready_count == 1
    assert len(s[0].goal_excerpt) == 160


def test_index_written_and_reused(tmp_path, monkeypatch):
    repo = JsonProjectRepository(tmp_path)
    repo.save(project(), 0)
    repo.list_summaries()
    assert (tmp_path / "index.json").exists()

    def no_rebuild(text):
        pytest.fail("index was rebuilt although fresh")

    monkeypatch.setattr("planner.adapters.storage_json.repository.load_project", no_rebuild)
    assert len(repo.list_summaries()) == 1


def test_corrupt_index_is_rebuilt(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    repo.save(project(), 0)
    (tmp_path / "index.json").write_text("{oops")
    assert len(repo.list_summaries()) == 1


def test_project_deleted_by_hand_disappears(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(), 0)
    repo.list_summaries()
    (tmp_path / f"{p.id}.json").unlink()
    assert repo.list_summaries() == []


def test_file_changed_elsewhere_refreshes_summary(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(), 0)
    repo.list_summaries()
    f = tmp_path / f"{p.id}.json"
    data = json.loads(f.read_text())
    data["title"] = "Renamed"
    f.write_text(json.dumps(data))
    os.utime(f, ns=(1, 1))
    assert JsonProjectRepository(tmp_path).list_summaries()[0].title == "Renamed"


def test_stray_files_ignored(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    repo.save(project(), 0)
    for name in (".DS_Store", "notes.json", f"{uuid4()}.json.tmp"):
        (tmp_path / name).write_text("x")
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.name != "index.json"}
    assert len(repo.list_summaries()) == 1
    after = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.name != "index.json"}
    assert after == before


def test_unreadable_project_listed_last(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    repo.save(project(), 0)
    (tmp_path / f"{uuid4()}.json").write_text("{broken")
    s = repo.list_summaries()
    assert [x.readable for x in s] == [True, False]
    assert s[1].error


def test_save_and_trash_update_index(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(title="A"), 0)
    repo.list_summaries()
    repo.save(p.model_copy(update={"title": "B"}), 1)
    assert repo.list_summaries()[0].title == "B"
    repo.trash(p.id)
    assert repo.list_summaries() == []


def test_empty_or_missing_root(tmp_path):
    assert JsonProjectRepository(tmp_path / "nope").list_summaries() == []
