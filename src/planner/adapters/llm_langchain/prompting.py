"""What the model receives: system prompt, project payload, history, `respond` schema (wiki 09)."""

import copy
import json
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Annotated, Any, Union

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from planner.domain import ChatMessage, Project, Role
from planner.domain.operations import LLM_OPERATIONS

RESPOND_TOOL_NAME = "respond"
HISTORY_LIMIT = 20
SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / "system.md").read_text(encoding="utf-8")

_LlmOperation = Annotated[Union[*LLM_OPERATIONS], Field(discriminator="op")]  # type: ignore[valid-type]


class _Respond(BaseModel):
    message: str = Field(description="Text shown to the user in the chat.")
    operations: list[_LlmOperation] = Field(
        description="The change set, applied in order; empty for clarifying questions."
    )


def _portable(node: Any, defs: dict[str, Any]) -> Any:
    """Inline $refs and drop keywords some providers reject (oneOf, discriminator, const, title)."""
    if isinstance(node, list):
        return [_portable(item, defs) for item in node]
    if not isinstance(node, dict):
        return node
    if "$ref" in node:
        return _portable(copy.deepcopy(defs[node["$ref"].rsplit("/", 1)[-1]]), defs)
    out: dict[str, Any] = {}
    for key, value in node.items():
        if key in ("$defs", "discriminator", "title"):
            continue
        if key == "const":
            out["enum"] = [value]
        elif key == "oneOf":
            out["anyOf"] = _portable(value, defs)
        elif key == "properties":  # property names are data, not keywords
            out[key] = {name: _portable(sub, defs) for name, sub in value.items()}
        else:
            out[key] = _portable(value, defs)
    return out


def respond_tool_schema() -> dict[str, Any]:
    raw = _Respond.model_json_schema()
    params = _portable(raw, raw.get("$defs", {}))
    for variant in params["properties"]["operations"]["items"]["anyOf"]:
        if variant["properties"]["op"]["enum"] == ["add_node"]:
            new_node = variant["properties"]["node"]
            new_node["required"] = [*new_node.get("required", []), "done_when"]
            new_node["properties"]["done_when"]["minLength"] = 1
    return {
        "type": "function",
        "function": {
            "name": RESPOND_TOOL_NAME,
            "description": "Your final answer: a chat message and the change set to apply.",
            "parameters": params,
        },
    }


def _payload(project: Project, today: date) -> str:
    data = project.model_dump(
        mode="json", include={"title", "goal", "context", "next_node_seq", "nodes"}
    )
    data["today"] = today.isoformat()
    return json.dumps(data, ensure_ascii=False, indent=1)


def build_messages(
    project: Project, history: Sequence[ChatMessage], user_message: str, today: date
) -> list[BaseMessage]:
    past: list[BaseMessage] = [
        HumanMessage(m.content) if m.role is Role.USER else AIMessage(m.content)
        for m in history[-HISTORY_LIMIT:]
    ]
    return [
        SystemMessage(SYSTEM_PROMPT),
        SystemMessage("Current project (JSON):\n" + _payload(project, today)),
        *past,
        HumanMessage(user_message),
    ]
