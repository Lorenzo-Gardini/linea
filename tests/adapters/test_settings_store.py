import stat
from pathlib import Path

import pytest

from planner.adapters.config.store import JsonSettingsStore, SettingsError, default_settings_path
from planner.application.settings import (
    CliOverrides,
    LlmSettings,
    Provider,
    Settings,
    Source,
    Sourced,
)


def test_default_path_precedence(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert default_settings_path({}) == tmp_path / ".config/planner/settings.json"
    assert default_settings_path({"XDG_CONFIG_HOME": "/x"}) == Path("/x/planner/settings.json")
    env = {"PLANNER_CONFIG": "/y.json", "XDG_CONFIG_HOME": "/x"}
    assert default_settings_path(env) == Path("/y.json")


def test_missing_file_gives_defaults(tmp_path):
    store = JsonSettingsStore(tmp_path / "s.json", {}, CliOverrides())
    assert store.load().projects_dir.value is None


def test_save_then_load_with_mode_600(tmp_path):
    path = tmp_path / "cfg" / "s.json"
    store = JsonSettingsStore(path, {}, CliOverrides())
    store.save(
        Settings(
            projects_dir=str(tmp_path / "P"),
            llm=LlmSettings(provider="anthropic", api_keys={"anthropic": "sk-x"}),
        )
    )
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    r = store.load()
    assert r.projects_dir == Sourced(tmp_path / "P", Source.FILE)
    assert r.api_keys[Provider.ANTHROPIC].value == "sk-x"


def test_cli_values_are_not_persisted(tmp_path):
    path = tmp_path / "s.json"
    store = JsonSettingsStore(path, {}, CliOverrides(model="cli-model"))
    store.save(store.read_file())
    assert "cli-model" not in path.read_text()


@pytest.mark.parametrize("content", ["{oops", '{"schema_version": 9}', '{"language": "klingon"}'])
def test_corrupt_file_raises_and_is_not_rewritten(tmp_path, content):
    path = tmp_path / "s.json"
    path.write_text(content)
    with pytest.raises(SettingsError, match=r"s\.json"):
        JsonSettingsStore(path, {}, CliOverrides()).load()
    assert path.read_text() == content


def test_invalid_env_value_is_a_settings_error(tmp_path):
    store = JsonSettingsStore(tmp_path / "s.json", {"PLANNER_PROVIDER": "skynet"}, CliOverrides())
    with pytest.raises(SettingsError, match="PLANNER_PROVIDER"):
        store.load()
