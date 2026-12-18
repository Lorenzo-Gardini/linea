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


def _branches(node: dict[str, Any]) -> list[Any]:
    out: list[Any] = []
    for branch in node["anyOf"]:
        out.extend(_branches(branch) if "anyOf" in branch else [branch])
    return out


def _merge_objects(objects: list[dict[str, Any]]) -> dict[str, Any]:
    fields: dict[str, list[Any]] = {}
    variants = []
    for obj in objects:
        props = obj.get("properties", {})
        tags = [f"{n}={p['enum'][0]}" for n, p in props.items() if len(p.get("enum", ())) == 1]
        variants.append(f"{' '.join(tags) or 'variant'} needs {', '.join(obj.get('required', []))}")
        for name, sub in props.items():
            if sub not in fields.setdefault(name, []):
                fields[name].append(sub)
    merged: dict[str, Any] = {}
    for name, subs in fields.items():
        if len(subs) == 1:
            merged[name] = subs[0]
        elif all("enum" in sub for sub in subs):  # discriminator: one enum with every value
            merged[name] = {**subs[0], "enum": [v for sub in subs for v in sub["enum"]]}
            merged[name].pop("default", None)
        else:
            merged[name] = _simplify({"anyOf": subs})
    required = [
        r
        for r in objects[0].get("required", [])
        if all(r in o.get("required", []) for o in objects)
    ]
    return {
        "type": "object",
        "description": "; ".join(variants),
        "properties": merged,
        "required": required,
    }


def _simplify(node: Any) -> Any:
    """Merge unions of objects into one object, for converters that keep one anyOf branch."""
    if isinstance(node, list):
        return [_simplify(item) for item in node]
    if not isinstance(node, dict):
        return node
    node = {k: _simplify(v) for k, v in node.items() if k != "additionalProperties"}
    if "properties" in node:
        node["properties"] = {n: _simplify(sub) for n, sub in node["properties"].items()}
    if "anyOf" not in node:
        return node
    branches = _branches(node)
    objects = [b for b in branches if b.get("type") == "object"]
    nullable = any(b.get("type") == "null" for b in branches)
    if len(objects) < 2 or len(objects) + nullable != len(branches):
        return {**{k: v for k, v in node.items() if k != "anyOf"}, "anyOf": branches}
    merged = _merge_objects(objects)
    rest = {k: v for k, v in node.items() if k not in ("anyOf", "default")}
    return {**rest, "anyOf": [merged, {"type": "null"}]} if nullable else {**rest, **merged}


def respond_tool_schema(simple_unions: bool = False) -> dict[str, Any]:
    raw = _Respond.model_json_schema()
    params = _portable(raw, raw.get("$defs", {}))
    operations = params["properties"]["operations"]
    for variant in operations["items"]["anyOf"]:
        if variant["properties"]["op"]["enum"] == ["add_node"]:
            new_node = variant["properties"]["node"]
            new_node["required"] = [*new_node.get("required", []), "done_when"]
            new_node["properties"]["done_when"]["minLength"] = 1
    if simple_unions:  # Google: langchain-google-genai drops or truncates anyOf branches
        params = _simplify(params)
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
    window = list(history[-HISTORY_LIMIT:])
    while window and window[0].role is not Role.USER:  # some providers reject a leading answer
        window.pop(0)
    past: list[BaseMessage] = [
        HumanMessage(m.content) if m.role is Role.USER else AIMessage(m.content) for m in window
    ]
    return [
        SystemMessage(SYSTEM_PROMPT),
        SystemMessage("Current project (JSON):\n" + _payload(project, today)),
        *past,
        HumanMessage(user_message),
    ]
