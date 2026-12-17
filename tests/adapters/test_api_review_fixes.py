"""Regressions from the phase 3 final review."""

import json

import pytest

from planner.adapters.storage_json.folder import InvalidFolder, check_folder
from planner.domain import DomainError, ErrorCode, new_project
from tests.adapters.conftest import make_client
from tests.builders import T0


def test_ipv6_loopback_host_accepted(tmp_path, folder):
    c = make_client(tmp_path, folder, base_url="http://[::1]:8765")
    assert c.get("/api/settings").status_code == 200


@pytest.mark.parametrize("path", ["", "   ", "relative/dir", "~nosuchuser-xyz/p", "/tmp/a\x00b"])
def test_check_folder_rejects_empty_relative_and_bad_paths(path):
    with pytest.raises(InvalidFolder):
        check_folder(path, create=False)


def test_put_empty_projects_dir_is_rejected(client):
    r = client.put("/api/settings", json={"projects_dir": ""})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "invalid_folder"


def test_new_project_blank_title_is_domain_error():
    with pytest.raises(DomainError) as e:
        new_project("   ", T0)
    assert e.value.code is ErrorCode.INVALID_VALUE


def test_create_project_blank_title_is_422(client):
    r = client.post("/api/projects", json={"title": "  "})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "invalid_value"


def test_invalid_request_never_echoes_dict_keys(client):
    r = client.put("/api/settings", json={"api_keys": {"sk-ant-LEAKED-999999": "x"}})
    assert r.status_code == 422
    assert "LEAKED" not in r.text


def test_trash_with_unreadable_file_keeps_draft(client, folder):
    pid = client.post("/api/projects", json={"title": "P"}).json()["project"]["id"]
    client.post(f"/api/projects/{pid}/save")
    client.post(
        f"/api/projects/{pid}/changes",
        json={"operations": [{"op": "update_project", "changes": {"title": "Unsaved"}}]},
    )
    f = folder / f"{pid}.json"
    good = f.read_text()
    f.write_text("{garbage")
    assert client.delete(f"/api/projects/{pid}").status_code == 422
    f.write_text(good)
    assert client.get(f"/api/projects/{pid}").json()["project"]["title"] == "Unsaved"


@pytest.mark.parametrize("path", ["/api/docs", "/api/openapi.json"])
def test_no_api_docs_served(client, path):
    # Swagger UI would load assets from a CDN: outbound traffic not allowed by N3
    r = client.get(path)
    assert r.status_code == 404
    assert json.loads(r.text)["error"]["code"] == "not_found"
