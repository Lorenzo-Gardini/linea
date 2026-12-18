from types import SimpleNamespace

import pytest

from planner.cli import main


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for var in ("ANTHROPIC_API_KEY", "PLANNER_PROVIDER", "PLANNER_MODEL", "PLANNER_PROJECTS_DIR"):
        monkeypatch.delenv(var, raising=False)


@pytest.fixture(autouse=True)
def runs(monkeypatch):
    """Record the server start and the browser timer instead of running them."""
    rec = SimpleNamespace(server=None, browser=None)

    def fake_run(app, host, port, log_level):
        rec.server = {"host": host, "port": port, "log_level": log_level}

    class FakeTimer:
        def __init__(self, interval, function, args):
            rec.browser = args[0]

        def start(self):
            pass

    monkeypatch.setattr("planner.cli.uvicorn.run", fake_run)
    monkeypatch.setattr("planner.cli.threading.Timer", FakeTimer)
    return rec


def test_main_runs_server_with_flags(tmp_path, runs):
    assert (
        main(["--config", str(tmp_path / "s.json"), "--port", "9000", "--log-level", "DEBUG"]) == 0
    )
    assert runs.server == {"host": "127.0.0.1", "port": 9000, "log_level": "debug"}
    assert runs.browser == "http://127.0.0.1:9000"


def test_no_browser(tmp_path, runs):
    main(["--config", str(tmp_path / "s.json"), "--no-browser"])
    assert runs.browser is None
    assert runs.server is not None


def test_wildcard_host_opens_localhost(tmp_path, runs):
    main(["--config", str(tmp_path / "s.json"), "--host", "0.0.0.0"])
    assert runs.browser == "http://127.0.0.1:8765"


def test_invalid_log_level_exits(tmp_path):
    with pytest.raises(SystemExit):
        main(["--config", str(tmp_path / "s.json"), "--log-level", "loud"])


def test_corrupt_settings_does_not_start_server(tmp_path, runs):
    cfg = tmp_path / "s.json"
    cfg.write_text("{oops")
    assert main(["--config", str(cfg)]) == 2
    assert runs.server is None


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


def test_planner_logs_are_printed_at_the_chosen_level(tmp_path, capsys):
    import logging

    log = logging.getLogger("planner")
    saved = log.handlers[:], log.level
    try:
        main(["--config", str(tmp_path / "s.json"), "--no-browser", "--log-level", "debug"])
        logging.getLogger("planner.adapters.llm_langchain.planner").debug("hello debug")
        assert "hello debug" in capsys.readouterr().out
        main(["--config", str(tmp_path / "s.json"), "--no-browser", "--log-level", "info"])
        logging.getLogger("planner.x").debug("hidden")
        logging.getLogger("planner.x").info("shown")
        out = capsys.readouterr().out
        assert "shown" in out
        assert "hidden" not in out
        assert len(log.handlers) == 1  # configuring twice does not duplicate lines
    finally:
        log.handlers[:] = saved[0]
        log.setLevel(saved[1])


def test_api_key_without_provider_warns(tmp_path, capsys):
    main(["--config", str(tmp_path / "s.json"), "--no-browser", "--api-key", "sk-secret-123456"])
    err = capsys.readouterr().err
    assert "--api-key" in err and "provider" in err
    assert "sk-secret-123456" not in err
