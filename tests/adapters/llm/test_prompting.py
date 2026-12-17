import json
from datetime import date, timedelta

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from planner.adapters.llm_langchain.prompting import (
    SYSTEM_PROMPT,
    build_messages,
    respond_tool_schema,
)
from planner.domain import ChatMessage, Role
from tests.builders import T0, node, project

LLM_OPS = {
    "add_node",
    "update_node",
    "move_node",
    "delete_node",
    "add_dependency",
    "remove_dependency",
    "update_project",
}


def _variants() -> list[dict]:
    params = respond_tool_schema()["function"]["parameters"]
    return params["properties"]["operations"]["items"]["anyOf"]


def _op_name(variant: dict) -> str:
    return variant["properties"]["op"]["enum"][0]


def test_schema_lists_llm_operations_only() -> None:
    tool = respond_tool_schema()
    assert tool["function"]["name"] == "respond"
    assert {_op_name(v) for v in _variants()} == LLM_OPS
    assert set(tool["function"]["parameters"]["required"]) == {"message", "operations"}


def test_schema_is_portable() -> None:
    text = json.dumps(respond_tool_schema())
    for word in ('"$ref"', '"$defs"', '"oneOf"', '"discriminator"', '"const"'):
        assert word not in text
    assert '"title": "' not in text  # pydantic's model titles; the `title` property stays


def test_schema_add_node_requires_done_when() -> None:
    add = next(v for v in _variants() if _op_name(v) == "add_node")
    new_node = add["properties"]["node"]
    assert "done_when" in new_node["required"]
    assert new_node["properties"]["done_when"]["minLength"] == 1
    update = next(v for v in _variants() if _op_name(v) == "update_node")
    assert "done_when" not in json.dumps(update.get("required", []))


def test_payload_contains_nodes_completion_seq_and_today() -> None:
    p = project(node("n1", completed=True), node("n2", deps=["n1"]), goal="Run 10 km")
    messages = build_messages(p, [], "hello", date(2026, 12, 17))
    assert isinstance(messages[0], SystemMessage)
    payload_text = messages[1].content
    assert isinstance(payload_text, str)
    payload = json.loads(payload_text.split("\n", 1)[1])
    assert payload["goal"] == "Run 10 km"
    assert payload["next_node_seq"] == 3
    assert payload["today"] == "2026-12-17"
    assert [n["id"] for n in payload["nodes"]] == ["n1", "n2"]
    assert payload["nodes"][0]["completed"] is True
    assert payload["nodes"][1]["depends_on"] == ["n1"]
    assert "chat" not in payload
    assert messages[-1] == HumanMessage("hello")


def test_history_is_last_20_mapped_by_role() -> None:
    history = [
        ChatMessage(
            role=Role.USER if i % 2 == 0 else Role.ASSISTANT,
            content=f"m{i}",
            created_at=T0 + timedelta(minutes=i),
        )
        for i in range(25)
    ]
    messages = build_messages(project(), history, "new", date(2026, 12, 17))
    middle = messages[2:-1]
    assert [m.content for m in middle] == [f"m{i}" for i in range(5, 25)]
    assert isinstance(middle[0], AIMessage)  # m5 was an assistant message
    assert isinstance(middle[1], HumanMessage)


def test_system_prompt_rules() -> None:
    text = SYSTEM_PROMPT.lower()
    for phrase in (
        "respond",
        "done_when",
        "never invent dates",
        "next_node_seq",
        "two levels",
        "language",
        "completion",
        "cadence",
        "context",
        "siblings",
    ):
        assert phrase in text, phrase
