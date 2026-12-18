"""Open points from phase 1/4: immutable collections, strict parsing, LLM done_when."""

from datetime import date

import pytest
from pydantic import ValidationError

from planner.adapters.storage_json.codec import dump_project, load_project
from planner.domain import DomainError, ErrorCode, Origin, apply_change_set, parse_operations
from planner.domain.model import Node
from tests.builders import add, node, project


def test_project_lists_are_immutable():
    p = project(node("n1", deps=[]), node("n2", deps=["n1"]))
    with pytest.raises(AttributeError):
        p.nodes.append(node("n3"))  # type: ignore[attr-defined]
    with pytest.raises(AttributeError):
        p.node("n2").depends_on.append("n9")  # type: ignore[attr-defined]
    with pytest.raises(AttributeError):
        p.chat.append(None)  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    "bad", [0, 20270101, "2027-04-25T10:00:00", "2027-04-25T10:00:00+00:00", True]
)
def test_deadline_rejects_numbers_and_datetimes(bad):
    raw = [
        {
            "op": "add_node",
            "node": {"id": "n1", "title": "x", "timing": {"kind": "deadline", "date": bad}},
        }
    ]
    with pytest.raises(DomainError) as e:
        parse_operations(raw)
    assert e.value.code is ErrorCode.INVALID_VALUE


def test_deadline_accepts_iso_dates():
    raw = [
        {
            "op": "add_node",
            "node": {
                "id": "n1",
                "title": "x",
                "timing": {"kind": "deadline", "date": "2027-04-25"},
            },
        }
    ]
    op = parse_operations(raw)[0]
    assert op.node.timing.date == date(2027, 4, 25)  # type: ignore[union-attr]


@pytest.mark.parametrize("bad", ["yes", "true", 1, 0])
def test_completed_rejects_non_booleans(bad):
    with pytest.raises(DomainError):
        parse_operations([{"op": "set_completed", "id": "n1", "completed": bad}])
    with pytest.raises(ValidationError):
        Node.model_validate({"id": "n1", "title": "x", "completed": bad})


def test_llm_update_node_cannot_blank_done_when():
    p = project(node("n1", done_when="5 km"))
    ops = parse_operations([{"op": "update_node", "id": "n1", "changes": {"done_when": "  "}}])
    with pytest.raises(DomainError) as e:
        apply_change_set(p, ops, Origin.LLM)
    assert e.value.code is ErrorCode.INVALID_VALUE
    assert e.value.op_index == 0
    assert apply_change_set(p, ops, Origin.USER).node("n1").done_when == "  "  # the user may


def test_saved_files_still_load():
    p = apply_change_set(
        project(),
        [
            add("n1", timing={"kind": "deadline", "date": "2027-04-25"}),
            add("n2", depends_on=["n1"]),
        ],
        Origin.USER,
    )
    p = apply_change_set(
        p, parse_operations([{"op": "set_completed", "id": "n1", "completed": True}]), Origin.USER
    )
    again = load_project(dump_project(p))
    assert again == p
    assert again.node("n2").depends_on == ("n1",)
