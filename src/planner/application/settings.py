"""Settings and their resolution: CLI > environment > settings file > default (ADR-0006)."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Provider(StrEnum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GOOGLE = "google"
    XAI = "xai"
    LOCAL = "local"


class Language(StrEnum):
    EN = "en"
    IT = "it"


class Source(StrEnum):
    CLI = "cli"
    ENV = "env"
    FILE = "file"
    DEFAULT = "default"


_NO_INPUT_IN_ERRORS = ConfigDict(hide_input_in_errors=True)  # errors must never echo keys


class LlmSettings(BaseModel):
    model_config = _NO_INPUT_IN_ERRORS
    provider: Provider | None = None
    model: str | None = None
    base_url: str | None = None
    api_keys: dict[Provider, str | None] = Field(default={}, repr=False)


class Settings(BaseModel):
    """Contents of the settings file."""

    model_config = _NO_INPUT_IN_ERRORS
    schema_version: Literal[1] = 1
    projects_dir: str | None = None
    language: Language | None = None
    llm: LlmSettings = LlmSettings()


class CliOverrides(BaseModel):
    projects_dir: str | None = None
    provider: Provider | None = None
    model: str | None = None
    api_key: str | None = Field(default=None, repr=False)
    base_url: str | None = None
    language: Language | None = None


@dataclass(frozen=True)
class Sourced[T]:
    value: T
    source: Source


@dataclass(frozen=True)
class ResolvedSettings:
    projects_dir: Sourced[Path | None]
    language: Sourced[Language | None]
    provider: Sourced[Provider | None]
    model: Sourced[str | None]
    base_url: Sourced[str | None]
    api_keys: dict[Provider, Sourced[str | None]] = field(repr=False)


DEFAULT_MODELS: Mapping[Provider, str] = {Provider.ANTHROPIC: "claude-sonnet-5-5"}

ENV_API_KEYS: Mapping[Provider, str] = {
    Provider.ANTHROPIC: "ANTHROPIC_API_KEY",
    Provider.OPENAI: "OPENAI_API_KEY",
    Provider.GOOGLE: "GOOGLE_API_KEY",
    Provider.XAI: "XAI_API_KEY",
    Provider.LOCAL: "PLANNER_LOCAL_API_KEY",
}


def _pick(cli: str | None, env: str | None, file: str | None) -> Sourced[str | None]:
    for value, source in ((cli, Source.CLI), (env, Source.ENV), (file, Source.FILE)):
        if value:  # empty strings count as unset
            return Sourced(value, source)
    return Sourced(None, Source.DEFAULT)


def _enum[E: StrEnum](cls: type[E], picked: Sourced[str | None], var: str) -> Sourced[E | None]:
    if picked.value is None:
        return Sourced(None, picked.source)
    try:
        return Sourced(cls(picked.value), picked.source)
    except ValueError:
        allowed = ", ".join(cls)
        raise ValueError(f"{var}: invalid value {picked.value!r} (allowed: {allowed})") from None


def resolve_settings(file: Settings, env: Mapping[str, str], cli: CliOverrides) -> ResolvedSettings:
    provider = _enum(
        Provider,
        _pick(cli.provider, env.get("PLANNER_PROVIDER"), file.llm.provider),
        "PLANNER_PROVIDER",
    )
    language = _enum(
        Language,
        _pick(cli.language, env.get("PLANNER_LANGUAGE"), file.language),
        "PLANNER_LANGUAGE",
    )
    model = _pick(cli.model, env.get("PLANNER_MODEL"), file.llm.model)
    if model.value is None and provider.value is not None and provider.value in DEFAULT_MODELS:
        model = Sourced(DEFAULT_MODELS[provider.value], Source.DEFAULT)
    folder = _pick(cli.projects_dir, env.get("PLANNER_PROJECTS_DIR"), file.projects_dir)
    api_keys = {
        p: _pick(
            cli.api_key if p is provider.value else None,
            env.get(ENV_API_KEYS[p]),
            file.llm.api_keys.get(p),
        )
        for p in Provider
    }
    return ResolvedSettings(
        projects_dir=Sourced(
            Path(folder.value).expanduser() if folder.value else None, folder.source
        ),
        language=language,
        provider=provider,
        model=model,
        base_url=_pick(cli.base_url, env.get("PLANNER_BASE_URL"), file.llm.base_url),
        api_keys=api_keys,
    )


def mask_key(key: str | None) -> str | None:
    if key is None:
        return None
    return f"{key[:3]}…{key[-3:]}" if len(key) >= 12 else "…"  # never show half of a short key


class SourcedView(BaseModel):
    value: str | None
    source: Source


class SettingsView(BaseModel):
    """Settings as the UI sees them: every value with its source, keys masked."""

    settings_path: str
    projects_dir: SourcedView
    language: SourcedView
    provider: SourcedView
    model: SourcedView
    base_url: SourcedView
    api_keys: dict[Provider, SourcedView]
    needs_onboarding: bool


def _sv[T](item: Sourced[T]) -> SourcedView:
    return SourcedView(value=None if item.value is None else str(item.value), source=item.source)


def settings_view(resolved: ResolvedSettings, path: Path) -> SettingsView:
    return SettingsView(
        settings_path=str(path),
        projects_dir=_sv(resolved.projects_dir),
        language=_sv(resolved.language),
        provider=_sv(resolved.provider),
        model=_sv(resolved.model),
        base_url=_sv(resolved.base_url),
        api_keys={
            p: SourcedView(value=mask_key(s.value), source=s.source)
            for p, s in resolved.api_keys.items()
        },
        needs_onboarding=resolved.projects_dir.value is None,
    )


class SettingsPatch(BaseModel):
    """A partial update of the settings file; only the fields sent are changed."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    projects_dir: str | None = None
    language: Language | None = None
    provider: Provider | None = None
    model: str | None = None
    base_url: str | None = None
    api_keys: dict[Provider, str | None] = Field(default={}, repr=False)


def apply_patch(file: Settings, patch: SettingsPatch) -> Settings:
    sent = patch.model_fields_set
    top: dict[str, Any] = {k: getattr(patch, k) for k in ("projects_dir", "language") if k in sent}
    llm: dict[str, Any] = {
        k: getattr(patch, k) for k in ("provider", "model", "base_url") if k in sent
    }
    keys = dict(file.llm.api_keys)
    for provider, key in patch.api_keys.items():
        if key is not None and "…" in key:
            continue  # the client echoed the masked form: keep the real key
        keys[provider] = key
    return file.model_copy(
        update={**top, "llm": file.llm.model_copy(update={**llm, "api_keys": keys})}
    )
