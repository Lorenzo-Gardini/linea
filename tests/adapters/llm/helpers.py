"""Builders for LLM adapter tests."""

from pathlib import Path

from planner.application.settings import Provider, ResolvedSettings, Source, Sourced


def resolved(
    provider: Provider | None = Provider.ANTHROPIC,
    model: str | None = "some-model",
    key: str | None = "sk-test-key-123456",
    base_url: str | None = None,
) -> ResolvedSettings:
    keys: dict[Provider, Sourced[str | None]] = {p: Sourced(None, Source.DEFAULT) for p in Provider}
    if provider is not None:
        keys[provider] = Sourced(key, Source.CLI if key else Source.DEFAULT)
    return ResolvedSettings(
        projects_dir=Sourced(Path("/nowhere"), Source.FILE),
        language=Sourced(None, Source.DEFAULT),
        provider=Sourced(provider, Source.FILE),
        model=Sourced(model, Source.FILE),
        base_url=Sourced(base_url, Source.FILE),
        api_keys=keys,
    )
