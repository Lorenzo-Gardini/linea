"""A chat model that replays scripted replies: for tests and end-to-end runs (PLANNER_FAKE_LLM)."""

import asyncio
import json
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Self

from langchain_core.callbacks import AsyncCallbackManagerForLLMRun, CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field


def respond_call(message: str, operations: list[Any], call_id: str = "call_1") -> AIMessage:
    """An assistant turn that calls the `respond` tool."""
    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": "respond",
                "args": {"message": message, "operations": operations},
                "id": call_id,
                "type": "tool_call",
            }
        ],
    )


class ScriptedChatModel(BaseChatModel):
    responses: list[AIMessage]
    delays: list[float] = Field(default_factory=list)  # seconds before each reply (e2e "thinking")
    received: list[list[BaseMessage]] = Field(default_factory=list)
    bound_tools: list[Any] = Field(default_factory=list)
    bind_kwargs: dict[str, Any] = Field(default_factory=dict)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    @classmethod
    def from_file(cls, path: str | Path) -> Self:
        entries = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            responses=[
                AIMessage(content=e["text"])
                if "text" in e
                else respond_call(e["message"], e.get("operations", []), f"call_{i}")
                for i, e in enumerate(entries)
            ],
            delays=[float(e.get("delay_seconds", 0)) for e in entries],
        )

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> Any:
        self.bound_tools = list(tools)
        self.bind_kwargs = kwargs
        return self

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        delay = self.delays.pop(0) if self.delays else 0.0
        # taken before waiting: a cancelled call still uses up its entry
        result = self._reply(messages)
        if delay:
            await asyncio.sleep(delay)
        return result

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        delay = self.delays.pop(0) if self.delays else 0.0  # keep delays aligned with replies
        result = self._reply(messages)
        if delay:
            time.sleep(delay)
        return result

    def _reply(self, messages: list[BaseMessage]) -> ChatResult:
        self.received.append(list(messages))
        reply = self.responses.pop(0) if self.responses else AIMessage("(no more scripted replies)")
        return ChatResult(generations=[ChatGeneration(message=reply)])
