"""Regressions from the phase 2 final review."""

import json
import os
import shutil
from uuid import uuid4

import pytest

from planner.adapters.config.store import JsonSettingsStore, SettingsError
from planner.adapters.storage_json import JsonProjectRepository
from planner.adapters.storage_json.codec import dump_project
from planner.application.ports import UnreadableProject
from planner.application.settings import (
    CliOverrides,
    LlmSettings,
    Settings,
    resolve_settings,
)
from tests.builders import project

SECRET = "sk-ant-api03-SECRETSECRET-abcdef"


def test_unreadable_entry_refreshes_when_file_becomes_readable(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    p = project()
    valid = dump_project(p)
    f = tmp_path / f"{p.id}.json"
    f.write_text("X" + valid[1:])  # same size, broken JSON
    os.utime(f, ns=(10**18, 10**18))
    assert repo.list_summaries()[0].readable is False
    f.write_text(valid)
    os.utime(f, ns=(10**18, 10**18))  # same fingerprint, e.g. after a Planner upgrade or chmod
    assert repo.list_summaries()[0].readable is True


@pytest.mark.parametrize(
    "content",
    [
        json.dumps({"llm": {"api_keys": SECRET}}),
        json.dumps({"llm": {"api_keys": {"anthropic": [SECRET]}}}),
        '{"llm": {"api_keys": {"anthropic": "' + SECRET + '"}},}',
    ],
)
def test_settings_error_never_contains_the_key(tmp_path, content):
    path = tmp_path / "s.json"
    path.write_text(content)
    with pytest.raises(SettingsError) as e:
        JsonSettingsStore(path, {}, CliOverrides()).load()
    assert "SECRET" not in str(e.value)


def test_naive_timestamp_file_is_unreadable_not_a_crash(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    repo.save(project(), 0)
    other = project(id=uuid4())
    data = json.loads(dump_project(other))
    data["updated_at"] = "2026-12-20T18:40:00"
    (tmp_path / f"{other.id}.json").write_text(json.dumps(data))
    summaries = repo.list_summaries()
    assert [s.readable for s in summaries] == [True, False]
    with pytest.raises(UnreadableProject):
        repo.get(other.id)


def test_copied_file_under_another_name_is_unreadable(tmp_path):
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(), 0)
    copy_id = uuid4()
    shutil.copy(tmp_path / f"{p.id}.json", tmp_path / f"{copy_id}.json")
    with pytest.raises(UnreadableProject):
        repo.get(copy_id)
    assert [s.readable for s in repo.list_summaries()] == [True, False]


def test_unwritable_index_never_blocks(tmp_path):
    (tmp_path / "index.json").mkdir()
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(), 0)
    assert p.revision == 1
    assert len(repo.list_summaries()) == 1


def test_repr_never_shows_keys():
    file = Settings(llm=LlmSettings(provider="anthropic", api_keys={"anthropic": SECRET}))
    cli = CliOverrides(api_key=SECRET)
    for obj in (file, file.llm, cli, resolve_settings(file, {}, cli)):
        assert "SECRET" not in repr(obj)
