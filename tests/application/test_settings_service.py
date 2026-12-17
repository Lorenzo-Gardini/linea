from pathlib import Path

import pytest

from planner.adapters.storage_json.folder import InvalidFolder, check_folder
from planner.application.settings import (
    CliOverrides,
    Language,
    LlmSettings,
    Provider,
    Settings,
    SettingsPatch,
    apply_patch,
    mask_key,
    resolve_settings,
    settings_view,
)

SECRET = "sk-ant-api03-SECRETSECRET-abcdef"


def test_check_folder_create_and_writable(tmp_path):
    r = check_folder(str(tmp_path / "a" / "b"), create=True)
    assert r.created and r.exists and r.writable
    assert Path(r.path).is_dir()


def test_check_folder_missing_without_create(tmp_path):
    r = check_folder(str(tmp_path / "x"), create=False)
    assert (r.exists, r.created) == (False, False)


def test_check_folder_expands_tilde(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert check_folder("~", create=False).path == str(tmp_path.resolve())


def test_check_folder_on_a_file_is_invalid(tmp_path):
    (tmp_path / "f").write_text("x")
    with pytest.raises(InvalidFolder):
        check_folder(str(tmp_path / "f"), create=True)


def test_settings_view_masks_and_flags_onboarding(tmp_path):
    file = Settings(llm=LlmSettings(provider="anthropic", api_keys={"anthropic": SECRET}))
    v = settings_view(resolve_settings(file, {}, CliOverrides()), tmp_path / "s.json")
    assert v.needs_onboarding
    assert v.api_keys[Provider.ANTHROPIC].value == mask_key(SECRET)
    assert SECRET not in v.model_dump_json()


def test_settings_view_with_folder_does_not_need_onboarding(tmp_path):
    r = resolve_settings(Settings(projects_dir=str(tmp_path)), {}, CliOverrides())
    v = settings_view(r, tmp_path / "s.json")
    assert v.needs_onboarding is False
    assert v.projects_dir.value == str(tmp_path)


def test_patch_changes_only_given_fields():
    f = Settings(projects_dir="/a", llm=LlmSettings(model="m"))
    out = apply_patch(f, SettingsPatch(language="it"))
    assert (out.projects_dir, out.language, out.llm.model) == ("/a", Language.IT, "m")


def test_patch_merges_keys_clears_and_ignores_masked_echo():
    f = Settings(llm=LlmSettings(api_keys={"anthropic": SECRET, "openai": "sk-openai-xxxxxx"}))
    patch = SettingsPatch(
        api_keys={"anthropic": mask_key(SECRET), "openai": None, "xai": "xai-key-123456"}
    )
    out = apply_patch(f, patch)
    assert out.llm.api_keys == {
        Provider.ANTHROPIC: SECRET,
        Provider.OPENAI: None,
        Provider.XAI: "xai-key-123456",
    }


def test_patch_repr_and_errors_hide_keys():
    assert SECRET not in repr(SettingsPatch(api_keys={"anthropic": SECRET}))
    with pytest.raises(ValueError) as e:
        SettingsPatch.model_validate({"api_keys": {"anthropic": [SECRET]}})
    assert "SECRET" not in str(e.value)
