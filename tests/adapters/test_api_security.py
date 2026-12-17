from fastapi.testclient import TestClient

from tests.adapters.conftest import make_client


def test_post_without_custom_header_is_403(client):
    r = client.post("/api/projects", json={"title": "P"}, headers={"X-Planner": ""})
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "forbidden"


def test_get_without_header_is_allowed(tmp_path, folder):
    app = make_client(tmp_path, folder).app
    plain = TestClient(app, base_url="http://127.0.0.1")
    assert plain.get("/api/projects").status_code == 200


def test_foreign_host_rejected(tmp_path, folder):
    evil = make_client(tmp_path, folder, base_url="http://evil.example")
    assert evil.get("/api/settings").status_code == 400


def test_localhost_with_port_allowed(tmp_path, folder):
    local = make_client(tmp_path, folder, base_url="http://localhost:8765")
    assert local.get("/api/settings").status_code == 200


def test_static_traversal_blocked(tmp_path):
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("<html>app</html>")
    (tmp_path / "secret.txt").write_text("TOPSECRET")
    c = make_client(tmp_path, static_dir=static)
    for path in (
        "/../secret.txt",
        "/%2e%2e/secret.txt",
        "/..%2fsecret.txt",
        "/static/../../secret.txt",
    ):
        assert "TOPSECRET" not in c.get(path).text


def test_static_file_and_spa_fallback(tmp_path):
    static = tmp_path / "static"
    (static / "assets").mkdir(parents=True)
    (static / "index.html").write_text("<html>app</html>")
    (static / "assets" / "app.js").write_text("console.log(1)")
    c = make_client(tmp_path, static_dir=static)
    assert c.get("/assets/app.js").text == "console.log(1)"
    assert c.get("/projects/123").text == "<html>app</html>"
    assert c.get("/").text == "<html>app</html>"


def test_placeholder_without_build(tmp_path):
    r = make_client(tmp_path).get("/")
    assert r.status_code == 200
    assert "npm run build" in r.text


def test_unknown_api_path_is_json_404(client):
    r = client.get("/api/nope")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"
