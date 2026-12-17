import inspect
import json
from uuid import UUID, uuid4

from fastapi.routing import APIRoute

from planner.adapters.storage_json import JsonProjectRepository
from tests.adapters.conftest import make_client

SECRET = "sk-ant-api03-SECRETSECRET-abcdef"
ADD_N1 = {"op": "add_node", "node": {"id": "n1", "title": "A"}}


def create(client, title="P"):
    r = client.post("/api/projects", json={"title": title})
    assert r.status_code == 201
    return r.json()["project"]["id"]


def test_settings_get_masks_keys_and_flags_onboarding(client_no_folder):
    client_no_folder.put("/api/settings", json={"api_keys": {"anthropic": SECRET}})
    r = client_no_folder.get("/api/settings")
    assert r.status_code == 200
    assert r.json()["needs_onboarding"] is True
    assert SECRET not in r.text
    assert r.json()["api_keys"]["anthropic"]["value"] == "sk-…def"


def test_projects_require_folder(client_no_folder):
    r = client_no_folder.get("/api/projects")
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "no_projects_dir"


def test_onboarding_flow(client_no_folder, tmp_path):
    target = tmp_path / "Planner"
    r = client_no_folder.post(
        "/api/settings/validate-folder", json={"path": str(target), "create": True}
    )
    assert r.json() == {
        "path": str(target.resolve()),
        "exists": True,
        "writable": True,
        "created": True,
    }
    r = client_no_folder.put("/api/settings", json={"projects_dir": str(target)})
    assert r.json()["needs_onboarding"] is False
    assert client_no_folder.get("/api/projects").json() == []


def test_put_settings_rejects_missing_folder(client, tmp_path):
    r = client.put("/api/settings", json={"projects_dir": str(tmp_path / "missing")})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "invalid_folder"


def test_bad_settings_body_never_echoes_key(client):
    r = client.put("/api/settings", json={"api_keys": {"anthropic": [SECRET]}})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "invalid_request"
    assert SECRET not in r.text


def test_create_change_save_list(client):
    pid = create(client)
    r = client.post(f"/api/projects/{pid}/changes", json={"operations": [ADD_N1]})
    assert r.status_code == 200
    assert r.json()["nodes"]["n1"]["status"] == "ready"
    r = client.post(f"/api/projects/{pid}/save", json={})
    assert r.json()["project"]["revision"] == 1
    assert r.json()["dirty"] is False
    assert [p["id"] for p in client.get("/api/projects").json()] == [pid]
    assert client.get(f"/api/projects/{pid}").json()["project"]["nodes"][0]["id"] == "n1"


def test_save_without_body(client):
    pid = create(client)
    assert client.post(f"/api/projects/{pid}/save").status_code == 200


def test_domain_error_is_422_with_op_index(client):
    pid = create(client)
    r = client.post(
        f"/api/projects/{pid}/changes", json={"operations": [{"op": "delete_node", "id": "n9"}]}
    )
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "unknown_node"
    assert r.json()["error"]["op_index"] == 0


def test_invalid_operation_payload_is_422(client):
    pid = create(client)
    r = client.post(f"/api/projects/{pid}/changes", json={"operations": [{"op": "explode"}]})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "invalid_value"


def test_conflict_is_409_with_revisions(client, folder):
    pid = create(client)
    client.post(f"/api/projects/{pid}/save")
    client.post(
        f"/api/projects/{pid}/changes",
        json={"operations": [{"op": "update_project", "changes": {"title": "Mine"}}]},
    )
    repo = JsonProjectRepository(folder)
    repo.save(repo.get(UUID(pid)), 1)  # another tab saved: revision 2 on disk
    r = client.post(f"/api/projects/{pid}/save", json={})
    assert r.status_code == 409
    assert r.json()["error"] | {"message": None} == {
        "code": "revision_conflict",
        "message": None,
        "op_index": None,
        "expected": 1,
        "actual": 2,
    }
    r = client.post(f"/api/projects/{pid}/save", json={"force": True})
    assert r.status_code == 200
    assert r.json()["project"]["title"] == "Mine"


def test_discard_never_saved_abandons(client):
    pid = create(client)
    assert client.post(f"/api/projects/{pid}/discard").json() == {"abandoned": True}
    assert client.get(f"/api/projects/{pid}").status_code == 404


def test_discard_saved_project_returns_view(client):
    pid = create(client)
    client.post(f"/api/projects/{pid}/save")
    client.post(f"/api/projects/{pid}/changes", json={"operations": [ADD_N1]})
    r = client.post(f"/api/projects/{pid}/discard")
    assert r.json()["dirty"] is False
    assert r.json()["project"]["nodes"] == []


def test_delete_moves_to_trash(client, folder):
    pid = create(client)
    client.post(f"/api/projects/{pid}/save")
    assert client.delete(f"/api/projects/{pid}").status_code == 204
    assert (folder / ".trash" / f"{pid}.json").exists()
    assert client.get("/api/projects").json() == []


def test_unknown_project_404(client):
    r = client.get(f"/api/projects/{uuid4()}")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_unreadable_project_422(client, folder):
    pid = uuid4()
    (folder / f"{pid}.json").write_text("{broken")
    r = client.get(f"/api/projects/{pid}")
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "unreadable"


def test_folder_change_clears_drafts(client, tmp_path):
    pid = create(client)
    other = tmp_path / "other"
    other.mkdir()
    assert client.put("/api/settings", json={"projects_dir": str(other)}).status_code == 200
    assert client.get(f"/api/projects/{pid}").status_code == 404
    assert client.post(f"/api/projects/{pid}/save").status_code == 404
    assert list(other.glob("*.json")) == []


def test_all_routes_are_async(tmp_path):
    app = make_client(tmp_path).app
    routes = [r for r in app.routes if isinstance(r, APIRoute)]
    assert routes
    assert all(inspect.iscoroutinefunction(r.endpoint) for r in routes)


def test_view_json_shape(client):
    pid = create(client)
    body = client.get(f"/api/projects/{pid}").json()
    assert set(body) == {
        "project",
        "progress",
        "ready_count",
        "nodes",
        "ghosts",
        "dirty",
        "base_revision",
    }
    assert json.dumps(body)
