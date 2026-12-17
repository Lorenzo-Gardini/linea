import pytest

from planner.cli import main


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for var in ("ANTHROPIC_API_KEY", "PLANNER_PROVIDER", "PLANNER_MODEL", "PLANNER_PROJECTS_DIR"):
        monkeypatch.delenv(var, raising=False)


def test_help_lists_flags(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--help"])
    out = capsys.readouterr().out
    assert e.value.code == 0
    for flag in ("--provider", "--api-key", "--projects-dir", "--no-browser", "--config"):
        assert flag in out


def test_main_prints_sources_and_masks_key(tmp_path, capsys):
    code = main(
        [
            "--config",
            str(tmp_path / "s.json"),
            "--provider",
            "anthropic",
            "--api-key",
            "sk-ant-secret-123",
            "--projects-dir",
            str(tmp_path),
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "sk-…123" in out
    assert "sk-ant-secret-123" not in out
    assert "(cli)" in out


def test_main_does_not_persist_cli_values(tmp_path):
    main(["--config", str(tmp_path / "s.json"), "--model", "m"])
    assert not (tmp_path / "s.json").exists()


def test_non_local_host_warns(tmp_path, capsys):
    main(["--config", str(tmp_path / "s.json"), "--host", "0.0.0.0"])
    assert "warning" in capsys.readouterr().err.lower()


def test_corrupt_settings_exit_code_2(tmp_path, capsys):
    cfg = tmp_path / "s.json"
    cfg.write_text("{oops")
    assert main(["--config", str(cfg)]) == 2
    assert "s.json" in capsys.readouterr().err
