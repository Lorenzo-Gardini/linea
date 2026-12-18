"""Open points from phase 2: file modes, symlinks, unreadable settings, vanishing files."""

import json
import os
import stat
from pathlib import Path

import pytest

from planner.adapters.atomic import write_atomic
from planner.adapters.config.store import JsonSettingsStore, SettingsError
from planner.adapters.storage_json import JsonProjectRepository
from planner.adapters.storage_json.codec import dump_project, load_project
from planner.application.settings import CliOverrides, Settings
from tests.builders import node, project


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def test_new_files_follow_the_umask(tmp_path):
    old = os.umask(0o022)
    try:
        write_atomic(tmp_path / "a.json", "{}")
    finally:
        os.umask(old)
    assert _mode(tmp_path / "a.json") == 0o644


def test_rewrite_keeps_the_existing_mode(tmp_path):
    target = tmp_path / "a.json"
    target.write_text("{}")
    target.chmod(0o640)
    write_atomic(target, '{"x": 1}')
    assert _mode(target) == 0o640


def test_settings_file_stays_private(tmp_path):
    store = JsonSettingsStore(tmp_path / "s.json", {}, CliOverrides())
    store.save(Settings(language="en"))
    assert _mode(tmp_path / "s.json") == 0o600


def test_writes_go_through_symlinks(tmp_path):
    real = tmp_path / "real.json"
    real.write_text("{}")
    link = tmp_path / "link.json"
    link.symlink_to(real)
    write_atomic(link, '{"x": 1}')
    assert link.is_symlink()
    assert real.read_text() == '{"x": 1}'


def test_settings_path_that_is_a_directory_is_a_settings_error(tmp_path):
    (tmp_path / "s.json").mkdir()
    with pytest.raises(SettingsError):
        JsonSettingsStore(tmp_path / "s.json", {}, CliOverrides()).load()


def test_listing_survives_a_file_deleted_after_glob(tmp_path, monkeypatch):
    repo = JsonProjectRepository(tmp_path)
    p = repo.save(project(node("n1")), None)
    real_stat = Path.stat

    def vanishing_stat(self: Path, *args, **kwargs):
        if self.name == f"{p.id}.json":
            raise FileNotFoundError(self)
        return real_stat(self, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", vanishing_stat)
    assert repo.list_summaries() == []


@pytest.mark.parametrize("bad", [True, 0, -1, "1", 1.0])
def test_schema_version_must_be_the_integer_one(bad):
    data = json.loads(dump_project(project(node("n1"))))
    data["schema_version"] = bad
    with pytest.raises(ValueError):
        load_project(json.dumps(data))
