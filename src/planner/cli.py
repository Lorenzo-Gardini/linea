"""`planner` command (docs/wiki/10-storage-and-configuration.md § Precedence)."""

import argparse
import logging
import os
import socket
import sys
import threading
import webbrowser
from collections.abc import Callable, Sequence
from pathlib import Path

import uvicorn

import planner
from planner.adapters.config.store import JsonSettingsStore, SettingsError, default_settings_path
from planner.adapters.web.app import DEFAULT_HOSTS, create_app
from planner.application.settings import CliOverrides, Language, Provider, mask_key

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
WILDCARD_HOSTS = {"0.0.0.0", "::"}
LOG_LEVELS = ("critical", "error", "warning", "info", "debug")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="planner",
        description="Turn personal goals into a plan of SMART activities. "
        "Flags override environment variables, which override the settings file; "
        "flags are never saved.",
    )
    parser.add_argument("--provider", choices=[p.value for p in Provider], help="LLM provider")
    parser.add_argument("--model", help="model name")
    parser.add_argument(
        "--api-key", help="API key for the active provider (prefer environment variables)"
    )
    parser.add_argument("--base-url", help="base URL of a local OpenAI-compatible server")
    parser.add_argument("--projects-dir", help="folder holding the project files")
    parser.add_argument("--language", choices=[lang.value for lang in Language])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    parser.add_argument("--config", help="settings file path")
    parser.add_argument(
        "--log-level",
        type=str.lower,
        choices=LOG_LEVELS,
        default=os.environ.get("PLANNER_LOG_LEVEL", "info").lower(),
    )
    return parser


def _configure_logging(level: str) -> None:
    """uvicorn configures only its own loggers: give `planner.*` a stdout handler (N13)."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(levelname)s:     %(name)s - %(message)s"))
    log = logging.getLogger("planner")
    log.handlers[:] = [handler]
    log.setLevel(level.upper())


class _Server(uvicorn.Server):
    """Calls `on_ready` once the port is bound: never before, never if binding fails."""

    def __init__(
        self, config: uvicorn.Config, on_ready: Callable[[], object] | None = None
    ) -> None:
        super().__init__(config)
        self.on_ready = on_ready

    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets)
        if self.started and self.on_ready is not None:
            self.on_ready()


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.log_level not in LOG_LEVELS:  # argparse does not check a default taken from the env
        print(
            f"planner: PLANNER_LOG_LEVEL must be one of {', '.join(LOG_LEVELS)}, "
            f"not {args.log_level!r}",
            file=sys.stderr,
        )
        return 2
    overrides = CliOverrides(
        projects_dir=args.projects_dir,
        provider=args.provider,
        model=args.model,
        api_key=args.api_key,
        base_url=args.base_url,
        language=args.language,
    )
    path = Path(args.config).expanduser() if args.config else default_settings_path(os.environ)
    store = JsonSettingsStore(path, os.environ, overrides)
    try:
        settings = store.load()
    except SettingsError as e:
        print(f"planner: {e}", file=sys.stderr)
        return 2
    if args.host not in LOCAL_HOSTS:
        print(
            f"planner: warning: listening on {args.host} exposes your plans and API keys "
            "to the network",
            file=sys.stderr,
        )
    provider = settings.provider.value
    if args.api_key and provider is None:
        print(
            "planner: warning: --api-key is ignored because no provider is set "
            "(add --provider, PLANNER_PROVIDER or choose one in Settings)",
            file=sys.stderr,
        )
    key = settings.api_keys[provider] if provider else None
    print(f"Settings file: {path}")
    for label, item in (
        ("Projects folder", settings.projects_dir),
        ("Language", settings.language),
        ("Provider", settings.provider),
        ("Model", settings.model),
        ("Base URL", settings.base_url),
    ):
        print(f"{label}: {item.value or '-'} ({item.source})")
    if key is not None:
        print(f"API key: {mask_key(key.value) or '-'} ({key.source})")
    extra = (
        [] if args.host in WILDCARD_HOSTS else [f"[{args.host}]" if ":" in args.host else args.host]
    )
    hosts = [*DEFAULT_HOSTS, *extra]
    app = create_app(
        store, static_dir=Path(planner.__file__).parent / "static", allowed_hosts=hosts
    )
    shown = "127.0.0.1" if args.host in WILDCARD_HOSTS else args.host
    url = f"http://{f'[{shown}]' if ':' in shown else shown}:{args.port}"  # IPv6 needs brackets
    print(f"Planner running at {url} (Ctrl+C to stop)")
    _configure_logging(args.log_level)
    config = uvicorn.Config(app, host=args.host, port=args.port, log_level=args.log_level)

    def open_browser() -> None:
        # off the event loop: a console browser (lynx, w3m) blocks until it exits
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()

    _Server(config, on_ready=None if args.no_browser else open_browser).run()
    return 0
