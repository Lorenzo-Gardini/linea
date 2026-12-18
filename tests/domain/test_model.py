from datetime import UTC, date, datetime

import pytest
from pydantic import ValidationError

from planner.domain.errors import DomainError, ErrorCode
from planner.domain.model import Effort, Node, TimingDeadline, TimingNone, new_project
from tests.builders import node, project

NOW = datetime(2026, 12, 17, tzinfo=UTC)


@pytest.mark.parametrize("bad", ["n0", "x1", "n01", "n", "1", "N1"])
def test_node_id_format_rejected(bad):
    with pytest.raises(ValidationError):
        node(bad)


@pytest.mark.parametrize("bad", ["", "   ", "\n\t"])
def test_blank_node_title_rejected(bad):
    with pytest.raises(ValidationError):
        node("n1", title=bad)


def test_blank_project_title_rejected():
    with pytest.raises(ValidationError):
        project(title="  ")


def test_defaults():
    n = node("n1")
    assert n.effort is Effort.MEDIUM
    assert n.timing == TimingNone()
    assert n.completed is False
    assert n.depends_on == ()


def test_timing_variants_parse():
    deadline = Node.model_validate(
        {"id": "n1", "title": "t", "timing": {"kind": "deadline", "date": "2027-03-01"}}
    )
    assert deadline.timing == TimingDeadline(kind="deadline", date=date(2027, 3, 1))
    cadence = Node.model_validate(
        {"id": "n1", "title": "t", "timing": {"kind": "cadence", "text": "3× per week"}}
    )
    assert cadence.timing.kind == "cadence" and cadence.timing.text == "3× per week"


@pytest.mark.parametrize(
    "timing",
    [
        {"kind": "deadline", "date": "2027-02-30"},
        {"kind": "cadence", "text": ""},
        {"kind": "weekly"},
    ],
)
def test_invalid_timing_rejected(timing):
    with pytest.raises(ValidationError):
        Node.model_validate({"id": "n1", "title": "t", "timing": timing})


def test_unknown_field_rejected():
    with pytest.raises(ValidationError):
        Node.model_validate({"id": "n1", "title": "t", "colour": "red"})


def test_project_lookup_and_children():
    p = project(node("n1"), node("n2", "n1"), node("n3", "n1"))
    assert p.node("n2").parent_id == "n1"
    assert [n.id for n in p.children_of("n1")] == ["n2", "n3"]
    assert [n.id for n in p.children_of(None)] == ["n1"]


def test_project_lookup_unknown_raises_domain_error():
    with pytest.raises(DomainError) as e:
        project().node("n9")
    assert e.value.code is ErrorCode.UNKNOWN_NODE


def test_new_project():
    p = new_project("Run 10 km", NOW)
    assert p.title == "Run 10 km"
    assert p.revision == 0
    assert p.next_node_seq == 1
    assert p.created_at == p.updated_at == NOW
