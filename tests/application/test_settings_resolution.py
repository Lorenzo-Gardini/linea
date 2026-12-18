import pytest

from planner.application.settings import (
    CliOverrides,
    LlmSettings,
    Provider,
    Settings,
    Source,
    Sourced,
    mask_key,
    resolve_settings,
)


def test_precedence_cli_over_env_over_file():
    file = Settings(llm=LlmSettings(provider="openai", model="f"))
    r = resolve_settings(file, {"PLANNER_MODEL": "e"}, CliOverrides(model="c"))
    assert r.model == Sourced("c", Source.CLI)
    assert r.provider == Sourced(Provider.OPENAI, Source.FILE)
    assert resolve_settings(file, {"PLANNER_MODEL": "e"}, CliOverrides()).model == Sourced(
        "e", Source.ENV
    )


def test_defaults():
    r = resolve_settings(Settings(), {}, CliOverrides())
    assert r.projects_dir == Sourced(None, Source.DEFAULT)
    assert r.provider.value is None
    assert r.model.value is None
    assert r.language == Sourced(None, Source.DEFAULT)


def test_default_model_for_provider():
    r = resolve_settings(Settings(), {}, CliOverrides(provider="anthropic"))
    assert r.model == Sourced("claude-sonnet-5-5", Source.DEFAULT)


def test_api_key_flag_applies_to_resolved_provider_only():
    file = Settings(llm=LlmSettings(provider="xai", api_keys={"openai": "sk-file"}))
    r = resolve_settings(file, {"ANTHROPIC_API_KEY": "sk-env"}, CliOverrides(api_key="sk-cli"))
    assert r.api_keys[Provider.XAI] == Sourced("sk-cli", Source.CLI)
    assert r.api_keys[Provider.ANTHROPIC] == Sourced("sk-env", Source.ENV)
    assert r.api_keys[Provider.OPENAI] == Sourced("sk-file", Source.FILE)
    assert r.api_keys[Provider.GOOGLE] == Sourced(None, Source.DEFAULT)


@pytest.mark.parametrize("src", ["cli", "env", "file"])
def test_projects_dir_tilde_expanded(src, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    file = Settings(projects_dir="~/P") if src == "file" else Settings()
    env = {"PLANNER_PROJECTS_DIR": "~/P"} if src == "env" else {}
    cli = CliOverrides(projects_dir="~/P") if src == "cli" else CliOverrides()
    assert resolve_settings(file, env, cli).projects_dir.value == tmp_path / "P"


def test_empty_env_is_unset():
    r = resolve_settings(Settings(), {"PLANNER_MODEL": ""}, CliOverrides())
    assert r.model.source is Source.DEFAULT


@pytest.mark.parametrize("var", ["PLANNER_PROVIDER", "PLANNER_LANGUAGE"])
def test_invalid_env_value_names_variable(var):
    with pytest.raises(ValueError, match=var):
        resolve_settings(Settings(), {var: "skynet"}, CliOverrides())


@pytest.mark.parametrize(
    ("key", "masked"),
    [
        ("sk-ant-api03-abcdefa3f", "sk-…a3f"),
        ("short", "…"),
        ("sk-1234567", "…"),  # 10 characters: showing 6 of them would reveal most of the key
        ("sk-12345678", "…"),
        (None, None),
    ],
)
def test_mask_key(key, masked):
    assert mask_key(key) == masked
