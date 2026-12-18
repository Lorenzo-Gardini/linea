"""Settings file (mode 600) resolved against environment and CLI (ADR-0006)."""

import json
from collections.abc import Mapping
from pathlib import Path

from pydantic import ValidationError

from planner.adapters.atomic import write_atomic
from planner.application.settings import CliOverrides, ResolvedSettings, Settings, resolve_settings


class SettingsError(Exception):
    """Unusable settings: a corrupt settings file or an invalid environment value."""


def default_settings_path(env: Mapping[str, str]) -> Path:
    if env.get("PLANNER_CONFIG"):
        return Path(env["PLANNER_CONFIG"]).expanduser()
    if env.get("XDG_CONFIG_HOME"):
        return Path(env["XDG_CONFIG_HOME"]) / "planner" / "settings.json"
    return Path.home() / ".config" / "planner" / "settings.json"


class JsonSettingsStore:
    def __init__(self, path: Path, env: Mapping[str, str], cli: CliOverrides) -> None:
        self.path = path
        self.env = env
        self.cli = cli

    def read_file(self) -> Settings:
        if not self.path.exists():
            return Settings()
        try:
            return Settings.model_validate_json(self.path.read_text(encoding="utf-8"))
        except (ValidationError, ValueError) as e:
            # never "repair" the file: it may hold the user's API keys
            raise SettingsError(f"settings file {self.path} is not valid: {e}") from e
        except OSError as e:  # a directory, no permission, ...
            raise SettingsError(f"settings file {self.path} cannot be read: {e.strerror}") from e

    def load(self) -> ResolvedSettings:
        file = self.read_file()
        try:
            return resolve_settings(file, self.env, self.cli)
        except ValueError as e:
            raise SettingsError(str(e)) from e

    def save(self, settings: Settings) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(settings.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
        write_atomic(self.path, text, mode=0o600)
