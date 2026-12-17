import pytest
from fastapi.testclient import TestClient

from planner.adapters.config.store import JsonSettingsStore
from planner.adapters.web.app import create_app
from planner.application.settings import CliOverrides, Settings

HEADERS = {"X-Planner": "1"}


def make_client(tmp_path, folder=None, static_dir=None, base_url="http://127.0.0.1"):
    store = JsonSettingsStore(tmp_path / "s.json", {}, CliOverrides())
    if folder is not None:
        store.save(Settings(projects_dir=str(folder)))
    app = create_app(store, static_dir=static_dir or tmp_path / "no-static")
    return TestClient(app, base_url=base_url, headers=HEADERS)


@pytest.fixture
def folder(tmp_path):
    path = tmp_path / "projects"
    path.mkdir()
    return path


@pytest.fixture
def client(tmp_path, folder):
    return make_client(tmp_path, folder)


@pytest.fixture
def client_no_folder(tmp_path):
    return make_client(tmp_path)
