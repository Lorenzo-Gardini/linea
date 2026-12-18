import asyncio
import json
from pathlib import Path

import pytest
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_xai import ChatXAI

from planner.adapters.llm_langchain.factory import build_chat_model, scrub
from planner.adapters.llm_langchain.scripted import ScriptedChatModel, respond_call
from planner.application.ports import LlmNotConfigured
from planner.application.settings import Provider
from tests.adapters.llm.helpers import resolved

KEY = "sk-test-key-123456"


@pytest.mark.parametrize(
    ("provider", "cls", "key_field"),
    [
        (Provider.ANTHROPIC, ChatAnthropic, "anthropic_api_key"),
        (Provider.OPENAI, ChatOpenAI, "openai_api_key"),
        (Provider.GOOGLE, ChatGoogleGenerativeAI, "google_api_key"),
        (Provider.XAI, ChatXAI, "xai_api_key"),
    ],
)
def test_cloud_providers_build_expected_classes(
    provider: Provider, cls: type, key_field: str
) -> None:
    model = build_chat_model(resolved(provider), env={})
    assert isinstance(model, cls)
    assert getattr(model, key_field).get_secret_value() == KEY


def test_local_without_key_uses_placeholder_and_base_url() -> None:
    model = build_chat_model(
        resolved(Provider.LOCAL, key=None, base_url="http://localhost:1234/v1"), env={}
    )
    assert isinstance(model, ChatOpenAI)
    assert model.openai_api_base == "http://localhost:1234/v1"
    assert model.openai_api_key is not None
    assert model.openai_api_key.get_secret_value() == "not-needed"


@pytest.mark.parametrize(
    "settings",
    [resolved(provider=None), resolved(model=None), resolved(key=None)],
    ids=["no-provider", "no-model", "no-key"],
)
def test_missing_provider_model_or_key_raises_not_configured(settings: object) -> None:
    with pytest.raises(LlmNotConfigured):
        build_chat_model(settings, env={})  # type: ignore[arg-type]


def test_fake_env_returns_scripted_model(tmp_path: Path) -> None:
    script = tmp_path / "script.json"
    script.write_text(
        json.dumps([{"message": "hi", "operations": []}, {"text": "plain"}]), encoding="utf-8"
    )
    model = build_chat_model(resolved(provider=None), env={"PLANNER_FAKE_LLM": str(script)})
    assert isinstance(model, ScriptedChatModel)
    first = asyncio.run(model.ainvoke([HumanMessage("x")]))
    assert first.tool_calls[0]["name"] == "respond"
    assert first.tool_calls[0]["args"] == {"message": "hi", "operations": []}
    assert asyncio.run(model.ainvoke([HumanMessage("y")])).content == "plain"


def test_scrub_masks_every_key() -> None:
    text = scrub("bad key sk-ant-SECRET-123456 x", ["sk-ant-SECRET-123456", None])
    assert "sk-…456" in text
    assert "SECRET" not in text


def test_scripted_model_records_and_replays() -> None:
    model = ScriptedChatModel(responses=[respond_call("one", []), respond_call("two", [])])
    asyncio.run(model.ainvoke([HumanMessage("a")]))
    second = asyncio.run(model.ainvoke([HumanMessage("b")]))
    assert second.tool_calls[0]["args"]["message"] == "two"
    assert len(model.received) == 2
    assert model.received[1][0].content == "b"
    third = asyncio.run(model.ainvoke([HumanMessage("c")]))
    assert third.content == "(no more scripted replies)"


def test_scripted_delay_is_awaited(tmp_path: Path) -> None:
    import time

    script = tmp_path / "slow.json"
    script.write_text(json.dumps([{"message": "late", "delay_seconds": 0.2}]), encoding="utf-8")
    model = ScriptedChatModel.from_file(script)
    started = time.monotonic()
    reply = asyncio.run(model.ainvoke([HumanMessage("x")]))
    assert time.monotonic() - started >= 0.2
    assert reply.tool_calls[0]["args"]["message"] == "late"


def test_sync_invoke_keeps_delays_aligned(tmp_path: Path) -> None:
    script = tmp_path / "s.json"
    script.write_text(
        json.dumps([{"message": "a"}, {"message": "b", "delay_seconds": 0.05}]), encoding="utf-8"
    )
    model = ScriptedChatModel.from_file(script)
    model.invoke([HumanMessage("x")])  # sync path consumes entry 0 and its (zero) delay
    assert model.delays == [0.05]


def test_a_cancelled_scripted_call_consumes_its_entry() -> None:
    model = ScriptedChatModel(
        responses=[respond_call("late", []), respond_call("next", [])], delays=[5.0, 0.0]
    )

    async def run() -> str:
        call = asyncio.ensure_future(model.ainvoke([HumanMessage("a")]))
        await asyncio.sleep(0.05)
        call.cancel()
        await asyncio.gather(call, return_exceptions=True)
        reply = await model.ainvoke([HumanMessage("b")])
        return reply.tool_calls[0]["args"]["message"]

    assert asyncio.run(run()) == "next"
