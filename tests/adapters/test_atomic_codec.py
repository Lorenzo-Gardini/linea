import json
import os
import stat

import pytest

from planner.adapters.atomic import write_atomic
from planner.adapters.storage_json.codec import UnsupportedSchema, dump_project, load_project
from planner.domain import DomainError
from tests.builders import node, project


def test_write_atomic_replaces_content_and_leaves_no_temp(tmp_path):
    f = tmp_path / "a.json"
    f.write_text("old")
    write_atomic(f, "new")
    assert f.read_text() == "new"
    assert [p.name for p in tmp_path.iterdir()] == ["a.json"]


def test_write_atomic_sets_mode(tmp_path):
    f = tmp_path / "s.json"
    write_atomic(f, "{}", mode=0o600)
    assert stat.S_IMODE(f.stat().st_mode) == 0o600


def test_write_atomic_failure_keeps_old_file(tmp_path, monkeypatch):
    f = tmp_path / "a.json"
    f.write_text("old")

    def fail(*args):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError):
        write_atomic(f, "new")
    assert f.read_text() == "old"
    assert [p.name for p in tmp_path.iterdir()] == ["a.json"]


def test_dump_key_order_and_roundtrip():
    p = project(
        node("n1", completed=True),
        node("n2", deps=["n1"], timing={"kind": "cadence", "text": "3× per week"}),
    )
    text = dump_project(p)
    assert list(json.loads(text)) == [
        "schema_version",
        "id",
        "title",
        "goal",
        "context",
        "next_node_seq",
        "revision",
        "created_at",
        "updated_at",
        "nodes",
        "chat",
    ]
    assert "3× per week" in text
    assert load_project(text) == p


def test_load_rejects_newer_schema():
    data = json.loads(dump_project(project()))
    data["schema_version"] = 2
    with pytest.raises(UnsupportedSchema):
        load_project(json.dumps(data))


@pytest.mark.parametrize("text", ["{}", "{not json", "[]"])
def test_load_rejects_missing_schema_version_and_bad_json(text):
    with pytest.raises(ValueError):
        load_project(text)


def test_load_runs_invariants():
    data = json.loads(dump_project(project(node("n1"), node("n2"))))
    data["nodes"][0]["depends_on"] = ["n2"]
    data["nodes"][1]["depends_on"] = ["n1"]
    with pytest.raises(DomainError):
        load_project(json.dumps(data))
