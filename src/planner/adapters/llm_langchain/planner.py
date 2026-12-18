"""The assistant loop: tools, validation feedback and retries (docs/wiki/09 § Loop)."""

import asyncio
import logging
import time
from collections.abc import Callable, Sequence
from datetime import date
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.messages.tool import ToolCall
from langchain_core.utils.function_calling import convert_to_openai_tool
from pydantic import ValidationError

from planner.adapters.llm_langchain.factory import scrub
from planner.adapters.llm_langchain.prompting import (
    RESPOND_TOOL_NAME,
    build_messages,
    respond_tool_schema,
)
from planner.application.ports import (
    PlannerError,
    PlannerInvalid,
    PlannerReply,
    PlannerTool,
    ToolRegistry,
)
from planner.domain import ChatMessage, DomainError, ErrorCode, Operation, Project, parse_operations

log = logging.getLogger(__name__)

REMINDER = (
    "Answer by calling the respond tool, with your message and the operations (may be empty)."
)


class StaticToolRegistry:
    def __init__(self, tools: Sequence[PlannerTool] = ()) -> None:
        self._tools = list(tools)

    def tools(self) -> list[PlannerTool]:
        return list(self._tools)


def _tool_schema(tool: PlannerTool) -> dict[str, Any]:
    schema = convert_to_openai_tool(tool.args_schema)
    schema["function"]["name"] = tool.name
    schema["function"]["description"] = tool.description
    return schema


def _parse(args: dict[str, Any]) -> tuple[str, list[Operation]]:
    message = args.get("message", "")
    if not isinstance(message, str):
        raise DomainError(ErrorCode.INVALID_VALUE, "message must be a string")
    raw = args.get("operations", [])
    if not isinstance(raw, list):
        raise DomainError(ErrorCode.INVALID_VALUE, "operations must be a list")
    return message, parse_operations(raw)


def _describe(e: DomainError) -> str:
    where = f" at operation {e.op_index}" if e.op_index is not None else ""
    return f"{e.code.value}{where}: {e.message}"


class LangChainPlanner:
    def __init__(
        self,
        model: BaseChatModel,
        registry: ToolRegistry,
        *,
        force_tool: bool = True,
        simple_unions: bool = False,
        today: Callable[[], date] = date.today,
        timeout: float = 120.0,
        max_retries: int = 2,
        max_tool_rounds: int = 5,
        keys: Sequence[str | None] = (),
    ) -> None:
        self._model = model
        self._registry = registry
        self._force_tool = force_tool
        self._simple_unions = simple_unions
        self._today = today
        self._timeout = timeout
        self._max_retries = max_retries
        self._max_tool_rounds = max_tool_rounds
        self._keys = list(keys)

    async def respond(
        self,
        project: Project,
        history: list[ChatMessage],
        user_message: str,
        validate: Callable[[list[Operation]], None],
    ) -> PlannerReply:
        tools = {t.name: t for t in self._registry.tools()}
        schemas = [
            respond_tool_schema(self._simple_unions),
            *(_tool_schema(t) for t in tools.values()),
        ]
        extra = {"tool_choice": "any"} if self._force_tool else {}
        bound = self._model.bind_tools(schemas, **extra)
        messages = build_messages(project, history, user_message, self._today())
        retries = tool_rounds = attempt = 0
        reminded = False
        while True:
            attempt += 1
            reply = await self._call(bound, messages, attempt)
            messages.append(reply)
            calls = reply.tool_calls
            if reply.invalid_tool_calls:  # unparsable arguments: every call id needs an answer
                retries += 1
                if retries > self._max_retries:
                    raise PlannerInvalid(
                        "The assistant's changes could not be applied: malformed JSON"
                    )
                for bad in reply.invalid_tool_calls:
                    text = (
                        f"Invalid arguments ({bad.get('error')}). Call respond again, valid JSON."
                    )
                    messages.append(ToolMessage(text, tool_call_id=bad.get("id") or ""))
                for call in calls:
                    messages.append(ToolMessage("Not run.", tool_call_id=call["id"]))
                continue
            if not calls:
                if reminded:
                    if not reply.text.strip():  # never an empty bubble in the chat
                        raise PlannerError("the assistant gave an empty answer; try rephrasing")
                    return PlannerReply(message=reply.text, operations=[])
                reminded = True
                messages.append(HumanMessage(REMINDER))
                continue
            answer = next((c for c in calls if c["name"] == RESPOND_TOOL_NAME), None)
            if answer is None:
                tool_rounds += 1
                if tool_rounds > self._max_tool_rounds:
                    raise PlannerError("the assistant used too many tool rounds without answering")
                for call in calls:
                    result = await self._run_tool(tools, call, project)
                    messages.append(ToolMessage(result, tool_call_id=call["id"]))
                continue
            try:
                message, operations = _parse(answer["args"])
                validate(operations)
            except DomainError as e:
                retries += 1
                log.info("assistant change set rejected (%s), attempt %d", e.code.value, retries)
                if retries > self._max_retries:
                    raise PlannerInvalid(
                        f"The assistant's changes could not be applied: {_describe(e)}"
                    ) from e
                for call in calls:
                    text = (
                        f"Invalid change set: {_describe(e)}. Fix it and call respond again."
                        if call is answer
                        else "Not run: respond was called in the same turn."
                    )
                    messages.append(ToolMessage(text, tool_call_id=call["id"]))
                continue
            return PlannerReply(message=message, operations=operations)

    async def _call(self, bound: Any, messages: list[BaseMessage], attempt: int) -> AIMessage:
        started = time.monotonic()
        try:
            reply = await asyncio.wait_for(bound.ainvoke(messages), self._timeout)
        except TimeoutError as e:
            raise PlannerError(
                f"the assistant did not answer within {self._timeout:g} seconds"
            ) from e
        except Exception as e:  # provider SDKs raise many types; all become a key-free PlannerError
            raise PlannerError(scrub(f"{type(e).__name__}: {e}", self._keys)) from None
        log.info(
            "assistant call to %s, attempt %d, took %.1fs",
            type(self._model).__name__,
            attempt,
            time.monotonic() - started,
        )
        log.debug("assistant reply: %r, tool calls: %r", reply.content, reply.tool_calls)  # N13
        if not isinstance(reply, AIMessage):
            raise PlannerError("the assistant returned an unexpected reply")
        return reply

    async def _run_tool(
        self, tools: dict[str, PlannerTool], call: ToolCall, project: Project
    ) -> str:
        tool = tools.get(call["name"])
        if tool is None:
            return f"Unknown tool {call['name']!r}. Call respond to answer."
        try:
            return await tool.run(tool.args_schema.model_validate(call["args"]), project)
        except ValidationError as e:
            return f"Invalid arguments for {tool.name}: {e.errors(include_input=False)}"
        except Exception as e:  # a failing tool must not end the conversation
            return scrub(f"Tool {tool.name} failed: {type(e).__name__}: {e}", self._keys)
