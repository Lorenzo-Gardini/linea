import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

import pytest

from planner.adapters.drafts_memory import InMemoryDraftStore
from planner.adapters.storage_json import JsonProjectRepository
from planner.application.chat import ChangeSummary, ChatResult, ChatService
from planner.application.ports import PlannerError, PlannerReply
from planner.application.projects import ProjectService
from planner.domain import (
    ChatMessage,
    Operation,
    Project,
    Role,
    parse_operations,
)

T1 = datetime(2026, 12, 18, 10, 0, tzinfo=UTC)


def ops(*raw: dict) -> list[Operation]:
    return parse_operations(list(raw))


def add(id: str, **node: object) -> dict:
    return {"op": "add_node", "node": {"id": id, "title": f"T {id}", "done_when": "x", **node}}


class StubPlanner:
    """Returns a fixed reply after calling validate, optionally running `during` first."""

    def __init__(
        self,
        reply: PlannerReply | Exception,
        during: Callable[[], None] | None = None,
    ) -> None:
        self.reply = reply
        self.during = during
        self.calls: list[tuple[Project, list[ChatMessage], str]] = []

    async def respond(
        self,
        project: Project,
        history: list[ChatMessage],
        user_message: str,
        validate: Callable[[list[Operation]], None],
    ) -> PlannerReply:
        self.calls.append((project, history, user_message))
        await asyncio.sleep(0)
        if self.during:
            self.during()
        if isinstance(self.reply, Exception):
            raise self.reply
        validate(self.reply.operations)
        return self.reply


@pytest.fixture
def drafts() -> InMemoryDraftStore:
    return InMemoryDraftStore()


@pytest.fixture
def projects(tmp_path, drafts) -> ProjectService:
    return ProjectService(JsonProjectRepository(tmp_path), drafts, lambda: T1)


def chat(tmp_path, drafts, planner) -> ChatService:
    return ChatService(JsonProjectRepository(tmp_path), drafts, planner, lambda: T1)


def saved_project(projects: ProjectService, *raw: dict) -> UUID:
    pid = projects.create("P").project.id
    if raw:
        projects.apply_changes(pid, list(raw))
    projects.save(pid)
    return pid


def send(svc: ChatService, pid: UUID, text: str = "plan it") -> ChatResult:
    return asyncio.run(svc.send(pid, text))


def test_reply_applies_changes_and_records_messages(tmp_path, drafts, projects):
    pid = saved_project(projects)
    planner = StubPlanner(PlannerReply(message="Added", operations=ops(add("n1"))))
    result = send(chat(tmp_path, drafts, planner), pid, "add a step")
    assert result.reply == "Added"
    assert result.view.nodes["n1"].marker == "added"
    assert [(m.role, m.content) for m in result.view.project.chat] == [
        (Role.USER, "add a step"),
        (Role.ASSISTANT, "Added"),
    ]
    assert result.view.dirty


def test_failure_keeps_user_message_and_plan(tmp_path, drafts, projects):
    pid = saved_project(projects, add("n1"))
    planner = StubPlanner(PlannerError("down"))
    with pytest.raises(PlannerError):
        send(chat(tmp_path, drafts, planner), pid, "hello?")
    view = projects.view(pid)
    assert [m.content for m in view.project.chat] == ["hello?"]
    assert list(view.nodes) == ["n1"]
    assert all(n.marker is None for n in view.nodes.values())


def test_user_tick_during_thinking_is_preserved(tmp_path, drafts, projects):
    pid = saved_project(projects, add("n1"))
    tick = {"op": "set_completed", "id": "n1", "completed": True}
    planner = StubPlanner(
        PlannerReply(message="ok", operations=ops(add("n2"))),
        during=lambda: projects.apply_changes(pid, [tick]) and None,
    )
    result = send(chat(tmp_path, drafts, planner), pid)
    assert result.view.project.node("n1").completed is True
    assert "n2" in result.view.nodes


def test_summary_counts_this_change_set_only(tmp_path, drafts, projects):
    pid = saved_project(projects, add("n1"), add("n2"))
    projects.apply_changes(pid, [add("n3")])  # an earlier unsaved change
    reply = PlannerReply(
        message="ok",
        operations=ops(
            add("n4"),
            add("n5"),
            {"op": "update_node", "id": "n1", "changes": {"title": "Renamed"}},
            {"op": "delete_node", "id": "n2"},
        ),
    )
    result = send(chat(tmp_path, drafts, StubPlanner(reply)), pid)
    assert result.summary == ChangeSummary(added=2, modified=1, deleted=1)


def test_history_excludes_new_message(tmp_path, drafts, projects):
    pid = saved_project(projects)
    planner = StubPlanner(PlannerReply(message="ok", operations=[]))
    svc = chat(tmp_path, drafts, planner)
    send(svc, pid, "first")
    send(svc, pid, "second")
    _, history, message = planner.calls[1]
    assert message == "second"
    assert [m.content for m in history] == ["first", "ok"]


def test_never_saved_draft_chat_writes_nothing(tmp_path, drafts, projects):
    pid = projects.create("Draft only").project.id
    planner = StubPlanner(PlannerReply(message="ok", operations=ops(add("n1"))))
    result = send(chat(tmp_path, drafts, planner), pid)
    assert "n1" in result.view.nodes
    assert list(tmp_path.glob("*.json")) == []


def test_save_during_thinking_keeps_the_reply(tmp_path, drafts, projects):
    pid = saved_project(projects, add("n1"))
    planner = StubPlanner(
        PlannerReply(message="ok", operations=ops(add("n2"))),
        during=lambda: projects.save(pid) and None,
    )
    result = send(chat(tmp_path, drafts, planner), pid, "more")
    assert "n2" in result.view.nodes
    assert [m.content for m in result.view.project.chat] == ["more", "ok"]
    assert result.view.base_revision == 2


def test_cancelled_send_keeps_message_and_plan(tmp_path, drafts, projects):
    pid = saved_project(projects, add("n1"))

    class Forever(StubPlanner):
        async def respond(self, project, history, user_message, validate):
            await asyncio.Event().wait()
            raise AssertionError("unreachable")

    async def run():
        task = asyncio.create_task(
            chat(tmp_path, drafts, Forever(PlannerError("x"))).send(pid, "hi")
        )
        await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run())
    view = projects.view(pid)
    assert [m.content for m in view.project.chat] == ["hi"]
    assert list(view.nodes) == ["n1"]
