"""Open points from phase 3: error envelope, drafts vs a hand-edited folder, chat task lifetime."""

import asyncio
import json

from fastapi.testclient import TestClient

from planner.adapters.config.store import JsonSettingsStore
from planner.adapters.llm_langchain.scripted import ScriptedChatModel, respond_call
from planner.adapters.web.app import create_app
from planner.application.settings import CliOverrides, Settings
from tests.adapters.conftest import HEADERS


class BrokenStore(JsonSettingsStore):
    def load(self):  # type: ignore[override]
        raise RuntimeError("secret detail sk-should-not-leak")


def test_unexpected_error_uses_envelope(tmp_path):
    app = create_app(BrokenStore(tmp_path / "s.json", {}, CliOverrides()), static_dir=tmp_path)
    client = TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False)
    r = client.get("/api/settings")
    assert r.status_code == 500
    assert r.json() == {
        "error": {"code": "internal", "message": "unexpected error", "op_index": None}
    }
    assert "sk-should-not-leak" not in r.text


def test_draft_from_other_folder_is_not_saved(tmp_path):
    first, second = tmp_path / "a", tmp_path / "b"
    first.mkdir()
    second.mkdir()
    settings = tmp_path / "s.json"
    store = JsonSettingsStore(settings, {}, CliOverrides())
    store.save(Settings(projects_dir=str(first)))
    client = TestClient(
        create_app(store, static_dir=tmp_path), base_url="http://127.0.0.1", headers=HEADERS
    )
    pid = client.post("/api/projects", json={"title": "Draft in a"}).json()["project"]["id"]
    settings.write_text(json.dumps({"schema_version": 1, "projects_dir": str(second)}))  # by hand
    assert client.post(f"/api/projects/{pid}/save").status_code == 404
    assert list(second.glob("*.json")) == []


def test_chat_task_cancelled_with_route(tmp_path, folder):
    slow = ScriptedChatModel(
        responses=[
            respond_call(
                "late", [{"op": "add_node", "node": {"id": "n1", "title": "x", "done_when": "y"}}]
            )
        ],
        delays=[0.5],
    )
    store = JsonSettingsStore(
        tmp_path / "s.json", {}, CliOverrides(provider="anthropic", api_key="k" * 20)
    )
    store.save(Settings(projects_dir=str(folder)))
    app = create_app(store, static_dir=tmp_path, model_factory=lambda s: slow)
    client = TestClient(app, base_url="http://127.0.0.1", headers=HEADERS)
    pid = client.post("/api/projects", json={"title": "P"}).json()["project"]["id"]

    async def run() -> None:
        body = [{"type": "http.request", "body": json.dumps({"message": "hi"}).encode()}]

        async def receive() -> dict:
            if body:
                return body.pop(0)
            await asyncio.sleep(3600)  # the client never goes away
            return {"type": "http.disconnect"}

        async def send(message: dict) -> None:
            pass

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": f"/api/projects/{pid}/chat",
            "raw_path": f"/api/projects/{pid}/chat".encode(),
            "root_path": "",
            "query_string": b"",
            "headers": [
                (b"host", b"127.0.0.1"),
                (b"x-planner", b"1"),
                (b"content-type", b"application/json"),
            ],
            "client": ("127.0.0.1", 50000),
            "server": ("127.0.0.1", 80),
        }
        route = asyncio.ensure_future(app(scope, receive, send))
        await asyncio.sleep(0.1)
        route.cancel()  # e.g. the server shutting down
        await asyncio.gather(route, return_exceptions=True)
        await asyncio.sleep(0.8)  # longer than the model's delay

    asyncio.run(run())
    assert client.get(f"/api/projects/{pid}").json()["project"]["nodes"] == []


def test_chat_reply_is_dropped_when_the_folder_changed_meanwhile(tmp_path):
    first, second = tmp_path / "a", tmp_path / "b"
    first.mkdir()
    second.mkdir()
    settings = tmp_path / "s.json"
    slow = ScriptedChatModel(responses=[respond_call("late", [])], delays=[0.4])
    store = JsonSettingsStore(settings, {}, CliOverrides(provider="anthropic", api_key="k" * 20))
    store.save(Settings(projects_dir=str(first)))
    app = create_app(store, static_dir=tmp_path, model_factory=lambda s: slow)
    client = TestClient(app, base_url="http://127.0.0.1", headers=HEADERS)
    pid = client.post("/api/projects", json={"title": "In a"}).json()["project"]["id"]
    client.post(f"/api/projects/{pid}/save")

    async def call(method: str, path: str, body: bytes = b"") -> int:
        incoming = [{"type": "http.request", "body": body}]
        status: list[int] = []

        async def receive() -> dict:
            if incoming:
                return incoming.pop(0)
            await asyncio.sleep(3600)
            return {"type": "http.disconnect"}

        async def send(message: dict) -> None:
            if message["type"] == "http.response.start":
                status.append(message["status"])

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": path,
            "raw_path": path.encode(),
            "root_path": "",
            "query_string": b"",
            "headers": [
                (b"host", b"127.0.0.1"),
                (b"x-planner", b"1"),
                (b"content-type", b"application/json"),
            ],
            "client": ("127.0.0.1", 50000),
            "server": ("127.0.0.1", 80),
        }
        await app(scope, receive, send)
        return status[0]

    async def run() -> int:
        chat = asyncio.ensure_future(
            call("POST", f"/api/projects/{pid}/chat", json.dumps({"message": "hi"}).encode())
        )
        await asyncio.sleep(0.1)
        settings.write_text(json.dumps({"schema_version": 1, "projects_dir": str(second)}))
        assert await call("GET", "/api/projects") == 200  # another tab notices folder b
        return await chat

    assert asyncio.run(run()) == 409
    r = client.post(f"/api/projects/{pid}/save", json={"force": True})
    assert r.status_code == 404  # no draft of folder a can be saved into b
    assert list(second.glob("*.json")) == []
