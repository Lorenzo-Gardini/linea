"""Real provider calls. Opt-in: `uv run pytest -m llm` (each provider skipped without its key)."""

import asyncio
import os

import pytest

from planner.adapters.llm_langchain.factory import build_chat_model
from planner.adapters.llm_langchain.planner import LangChainPlanner, StaticToolRegistry
from planner.application.settings import DEFAULT_MODELS, ENV_API_KEYS, Provider
from planner.domain import Operation, Origin, apply_change_set, new_project
from tests.adapters.llm.helpers import resolved
from tests.builders import T0

pytestmark = pytest.mark.llm


@pytest.mark.parametrize("provider", list(Provider))
def test_provider_returns_a_valid_change_set(provider: Provider) -> None:
    key = os.environ.get(ENV_API_KEYS[provider])
    base_url = os.environ.get("PLANNER_SMOKE_LOCAL_URL")
    model = os.environ.get(f"PLANNER_SMOKE_{provider.name}_MODEL") or DEFAULT_MODELS.get(provider)
    if provider is Provider.LOCAL and not base_url:
        pytest.skip("set PLANNER_SMOKE_LOCAL_URL and PLANNER_SMOKE_LOCAL_MODEL")
    if provider is not Provider.LOCAL and not key:
        pytest.skip(f"set {ENV_API_KEYS[provider]}")
    if not model:
        pytest.skip(f"set PLANNER_SMOKE_{provider.name}_MODEL")
    chat_model = build_chat_model(resolved(provider, model, key, base_url), env={})
    planner = LangChainPlanner(
        chat_model,
        StaticToolRegistry(),
        force_tool=provider is not Provider.LOCAL,
        simple_unions=provider is Provider.GOOGLE,
        keys=[key],
    )
    project = new_project("Hydration", T0)

    def validate(ops: list[Operation]) -> None:
        apply_change_set(project, ops, Origin.LLM)

    reply = asyncio.run(
        planner.respond(
            project, [], "Plan: drink 2 litres of water a day. Generate the plan now.", validate
        )
    )
    assert reply.message
