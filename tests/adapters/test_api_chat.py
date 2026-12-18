import logging

from fastapi.testclient import TestClient

from planner.adapters.config.store import JsonSettingsStore
from planner.adapters.llm_langchain.scripted import ScriptedChatModel, respond_call
from planner.adapters.web.app import create_app
from planner.application.ports import LlmNotConfigured
from planner.application.settings import CliOverrides, Settings
from tests.adapters.conftest import HEADERS

KEY = "sk-secret-key-987654"
ADD = {"op": "add_node", "node": {"id": "n1", "title": "Walk", "done_when": "10 walks"}}
BAD = {"op": "delete_node", "id": "n9"}


def chat_client(tmp_path, folder, factory, provider="anthropic"):
    store = JsonSettingsStore(tmp_path / "s.json", {}, CliOverrides(api_key=KEY))
    store.save(
        Settings.model_validate({"projects_dir": str(folder), "llm": {"provider": provider}})
    )
    app = create_app(store, static_dir=tmp_path / "none", model_factory=factory)
    return TestClient(app, base_url="http://127.0.0.1", headers=HEADERS)


def scripted(*responses):
    model = ScriptedChatModel(responses=list(responses))
    return model, lambda settings: model


def new_project(client):
    return client.post("/api/projects", json={"title": "Walk more"}).json()["project"]["id"]


def test_chat_endpoint_with_scripted_model(tmp_path, folder):
    model, factory = scripted(respond_call("Added a walk", [ADD]))
    client = chat_client(tmp_path, folder, factory)
    pid = new_project(client)
    r = client.post(f"/api/projects/{pid}/chat", json={"message": "help"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["reply"] == "Added a walk"
    assert body["summary"] == {"added": 1, "modified": 0, "deleted": 0}
    assert "n1" in body["view"]["nodes"]
    assert model.bind_kwargs == {"tool_choice": "any"}


def test_chat_without_provider_is_409(tmp_path, folder):
    def factory(settings):
        raise LlmNotConfigured("choose an LLM provider and a model in settings")

    client = chat_client(tmp_path, folder, factory)
    pid = new_project(client)
    r = client.post(f"/api/projects/{pid}/chat", json={"message": "help"})
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "llm_not_configured"
    assert client.get(f"/api/projects/{pid}").json()["project"]["chat"] == []  # never sent


def test_chat_invalid_after_retries_is_422(tmp_path, folder):
    _, factory = scripted(*(respond_call("x", [BAD], f"c{i}") for i in range(3)))
    client = chat_client(tmp_path, folder, factory)
    pid = new_project(client)
    r = client.post(f"/api/projects/{pid}/chat", json={"message": "help"})
    assert r.status_code == 422
    error = r.json()["error"]
    assert error["code"] == "llm_invalid"
    assert error["message"].startswith("The assistant's changes could not be applied")
    chat = client.get(f"/api/projects/{pid}").json()["project"]["chat"]
    assert [m["content"] for m in chat] == ["help"]


class _Failing(ScriptedChatModel):
    async def _agenerate(self, *a, **kw):
        raise RuntimeError(f"Incorrect API key provided: {KEY}")


def test_provider_error_502_is_scrubbed(tmp_path, folder, caplog):
    model = _Failing(responses=[])
    client = chat_client(tmp_path, folder, lambda s: model)
    pid = new_project(client)
    with caplog.at_level(logging.DEBUG):
        r = client.post(f"/api/projects/{pid}/chat", json={"message": "help"})
    assert r.status_code == 502
    assert r.json()["error"]["code"] == "llm_error"
    assert KEY not in r.text
    assert KEY not in caplog.text


def test_local_provider_is_not_forced(tmp_path, folder):
    model, factory = scripted(respond_call("ok", []))
    client = chat_client(tmp_path, folder, factory, provider="local")
    pid = new_project(client)
    assert client.post(f"/api/projects/{pid}/chat", json={"message": "hi"}).status_code == 200
    assert model.bind_kwargs == {}


def test_test_llm_ok_and_not_configured(tmp_path, folder):
    from langchain_core.messages import AIMessage

    _, factory = scripted(AIMessage("OK"))
    client = chat_client(tmp_path, folder, factory)
    assert client.post("/api/settings/test-llm").json() == {"ok": True, "reply": "OK"}

    def unconfigured(settings):
        raise LlmNotConfigured("no API key configured for anthropic")

    client = chat_client(tmp_path, folder, unconfigured)
    r = client.post("/api/settings/test-llm")
    assert r.status_code == 200
    assert r.json() == {"ok": False, "error": "no API key configured for anthropic"}


def test_test_llm_error_is_scrubbed(tmp_path, folder):
    client = chat_client(tmp_path, folder, lambda s: _Failing(responses=[]))
    r = client.post("/api/settings/test-llm")
    assert r.json()["ok"] is False
    assert KEY not in r.text


def test_chat_requires_custom_header(tmp_path, folder):
    _, factory = scripted(respond_call("ok", []))
    client = chat_client(tmp_path, folder, factory)
    pid = new_project(client)
    r = client.post(f"/api/projects/{pid}/chat", json={"message": "hi"}, headers={"X-Planner": ""})
    assert r.status_code == 403


def test_google_gets_simple_unions(tmp_path, folder):
    model, factory = scripted(respond_call("ok", []))
    client = chat_client(tmp_path, folder, factory, provider="google")
    pid = new_project(client)
    assert client.post(f"/api/projects/{pid}/chat", json={"message": "hi"}).status_code == 200
    items = model.bound_tools[0]["function"]["parameters"]["properties"]["operations"]["items"]
    assert "anyOf" not in items


def test_fake_llm_script_spans_requests(tmp_path, folder, monkeypatch):
    import json

    script = tmp_path / "script.json"
    script.write_text(
        json.dumps([{"message": "first", "operations": []}, {"message": "second"}]),
        encoding="utf-8",
    )
    monkeypatch.setenv("PLANNER_FAKE_LLM", str(script))
    store = JsonSettingsStore(tmp_path / "s.json", {}, CliOverrides())
    store.save(Settings(projects_dir=str(folder)))
    client = TestClient(
        create_app(store, static_dir=tmp_path / "none"),
        base_url="http://127.0.0.1",
        headers=HEADERS,
    )
    pid = new_project(client)
    replies = [client.post(f"/api/projects/{pid}/chat", json={"message": m}).json() for m in "ab"]
    assert [r["reply"] for r in replies] == ["first", "second"]


def test_chat_is_cancelled_when_the_client_disconnects(tmp_path, folder):
    import asyncio
    import json

    slow = ScriptedChatModel(responses=[respond_call("late", [ADD])], delays=[5])
    client = chat_client(tmp_path, folder, lambda s: slow)
    pid = new_project(client)
    app = client.app

    async def run() -> list[dict]:
        incoming = [{"type": "http.request", "body": json.dumps({"message": "hi"}).encode()}]

        started = asyncio.get_running_loop().time()

        async def receive() -> dict:
            if incoming:
                return incoming.pop(0)
            if asyncio.get_running_loop().time() - started > 0.2:
                return {"type": "http.disconnect"}  # the UI's Cancel closed the connection
            await asyncio.sleep(3600)  # like uvicorn: nothing until the client goes away
            return {"type": "http.disconnect"}

        sent: list[dict] = []

        async def send(message: dict) -> None:
            sent.append(message)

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
        await asyncio.wait_for(app(scope, receive, send), 3)
        return sent

    sent = asyncio.run(run())
    assert sent[0]["status"] == 499
    project = client.get(f"/api/projects/{pid}").json()["project"]
    assert project["nodes"] == []
    assert [m["content"] for m in project["chat"]] == ["hi"]
