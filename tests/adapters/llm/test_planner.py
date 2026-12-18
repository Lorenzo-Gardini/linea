import asyncio
from collections.abc import Callable
from typing import Any

import pytest
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from pydantic import BaseModel

from planner.adapters.llm_langchain.planner import LangChainPlanner, StaticToolRegistry
from planner.adapters.llm_langchain.scripted import ScriptedChatModel, respond_call
from planner.application.ports import PlannerError, PlannerInvalid, PlannerReply
from planner.domain import Operation, Origin, Project, apply_change_set
from tests.builders import node, project

KEY = "sk-test-key-123456"
ADD_N2 = {"op": "add_node", "node": {"id": "n2", "title": "Walk", "done_when": "10 walks"}}
BAD_DEP = {"op": "add_dependency", "id": "n1", "depends_on": "n9"}


def _validator(p: Project) -> Callable[[list[Operation]], None]:
    def validate(ops: list[Operation]) -> None:
        apply_change_set(p, ops, Origin.LLM)

    return validate


def _run(model: ScriptedChatModel, p: Project | None = None, **kw: Any) -> PlannerReply:
    p = p or project(node("n1"))
    planner = LangChainPlanner(model, kw.pop("registry", StaticToolRegistry()), **kw)
    return asyncio.run(planner.respond(p, [], "plan it", _validator(p)))


def _tool_call(name: str, args: dict[str, Any], call_id: str = "t1") -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


def test_valid_reply() -> None:
    reply = _run(ScriptedChatModel(responses=[respond_call("Added a walk", [ADD_N2])]))
    assert reply.message == "Added a walk"
    assert [op.op for op in reply.operations] == ["add_node"]


def test_invalid_then_valid_retries_with_error_feedback() -> None:
    model = ScriptedChatModel(
        responses=[respond_call("x", [BAD_DEP], "c1"), respond_call("ok", [ADD_N2], "c2")]
    )
    assert _run(model).message == "ok"
    feedback = model.received[1][-1]
    assert isinstance(feedback, ToolMessage)
    assert feedback.tool_call_id == "c1"
    assert "unknown_node" in str(feedback.content)
    assert "operation 0" in str(feedback.content)


def test_three_invalid_replies_raise_planner_error() -> None:
    model = ScriptedChatModel(responses=[respond_call("x", [BAD_DEP], f"c{i}") for i in range(3)])
    with pytest.raises(PlannerInvalid, match="unknown_node"):
        _run(model)
    assert len(model.received) == 3


def test_set_completed_is_rejected_and_retried() -> None:
    tick = {"op": "set_completed", "id": "n1", "completed": True}
    model = ScriptedChatModel(responses=[respond_call("done", [tick]), respond_call("ok", [])])
    reply = _run(model)
    assert reply.operations == []
    assert "forbidden_origin" in str(model.received[1][-1].content)


def test_malformed_arguments_are_fed_back() -> None:
    bad = _tool_call("respond", {"operations": "nope"}, "c1")
    model = ScriptedChatModel(responses=[bad, respond_call("ok", [])])
    assert _run(model).message == "ok"
    assert "invalid_value" in str(model.received[1][-1].content)


def test_plain_text_twice_is_accepted_as_message() -> None:
    model = ScriptedChatModel(responses=[AIMessage("How fit are you?"), AIMessage("Tell me more")])
    reply = _run(model)
    assert reply == PlannerReply(message="Tell me more", operations=[])
    assert "respond" in str(model.received[1][-1].content)  # the reminder


class _Lookup(BaseModel):
    query: str


class _LookupTool:
    name = "lookup"
    description = "Look something up."
    args_schema = _Lookup

    def __init__(self) -> None:
        self.seen: list[str] = []

    async def run(self, args: BaseModel, project: Project) -> str:
        assert isinstance(args, _Lookup)
        self.seen.append(args.query)
        return f"found {args.query} in {project.title}"


def test_registry_tool_is_run_and_result_fed_back() -> None:
    tool = _LookupTool()
    model = ScriptedChatModel(
        responses=[_tool_call("lookup", {"query": "parks"}), respond_call("ok", [])]
    )
    assert _run(model, registry=StaticToolRegistry([tool])).message == "ok"
    assert tool.seen == ["parks"]
    result = model.received[1][-1]
    assert isinstance(result, ToolMessage)
    assert result.content == "found parks in Test project"
    names = [t["function"]["name"] for t in model.bound_tools]
    assert names == ["respond", "lookup"]


def test_unknown_tool_gets_error_then_respond_works() -> None:
    model = ScriptedChatModel(responses=[_tool_call("rm_rf", {}), respond_call("ok", [])])
    assert _run(model).message == "ok"
    assert "unknown tool" in str(model.received[1][-1].content).lower()


def test_tool_rounds_limit() -> None:
    model = ScriptedChatModel(responses=[_tool_call("rm_rf", {}, f"t{i}") for i in range(10)])
    with pytest.raises(PlannerError, match="tool"):
        _run(model)
    assert len(model.received) == 6  # first call + 5 tool rounds


class _Slow(ScriptedChatModel):
    async def _agenerate(self, messages: list[BaseMessage], *a: Any, **kw: Any) -> Any:
        await asyncio.sleep(1)
        raise AssertionError("unreachable")


def test_timeout_raises_planner_error() -> None:
    with pytest.raises(PlannerError, match="did not answer"):
        _run(_Slow(responses=[]), timeout=0.01)


class _Failing(ScriptedChatModel):
    async def _agenerate(self, messages: list[BaseMessage], *a: Any, **kw: Any) -> Any:
        raise RuntimeError(f"Incorrect API key provided: {KEY}")


def test_provider_error_is_scrubbed() -> None:
    with pytest.raises(PlannerError) as e:
        _run(_Failing(responses=[]), keys=[KEY])
    assert KEY not in str(e.value)
    assert "sk-…456" in str(e.value)
    assert not isinstance(e.value, PlannerInvalid)


def test_tools_bound_with_forced_choice() -> None:
    model = ScriptedChatModel(responses=[respond_call("ok", [])])
    _run(model)
    assert model.bind_kwargs == {"tool_choice": "any"}


def test_local_not_forced() -> None:
    model = ScriptedChatModel(responses=[respond_call("ok", [])])
    _run(model, force_tool=False)
    assert model.bind_kwargs == {}


def test_simple_unions_flag_reaches_bound_schema() -> None:
    model = ScriptedChatModel(responses=[respond_call("ok", [])])
    _run(model, simple_unions=True)
    items = model.bound_tools[0]["function"]["parameters"]["properties"]["operations"]["items"]
    assert "anyOf" not in items


def _broken(call_id: str) -> AIMessage:
    return AIMessage(
        content="",
        invalid_tool_calls=[
            {"name": "respond", "args": '{"message": "x", "oper', "id": call_id, "error": "bad"}
        ],
    )


def test_malformed_tool_call_json_is_answered_and_retried() -> None:
    model = ScriptedChatModel(responses=[_broken("c1"), respond_call("ok", [])])
    assert _run(model).message == "ok"
    feedback = model.received[1][-1]
    assert isinstance(feedback, ToolMessage)
    assert feedback.tool_call_id == "c1"
    assert "respond" in str(feedback.content)


def test_malformed_tool_calls_count_as_retries() -> None:
    model = ScriptedChatModel(responses=[_broken(f"c{i}") for i in range(3)])
    with pytest.raises(PlannerInvalid):
        _run(model)


def test_log_includes_attempt(caplog) -> None:
    import logging

    model = ScriptedChatModel(
        responses=[respond_call("x", [BAD_DEP], "c1"), respond_call("ok", [ADD_N2], "c2")]
    )
    with caplog.at_level(logging.INFO, logger="planner"):
        _run(model)
    assert "attempt 1" in caplog.text
    assert "attempt 2" in caplog.text


def test_blank_text_after_the_reminder_is_an_error() -> None:
    model = ScriptedChatModel(responses=[AIMessage(""), AIMessage("   ")])
    with pytest.raises(PlannerError, match="empty"):
        _run(model)
