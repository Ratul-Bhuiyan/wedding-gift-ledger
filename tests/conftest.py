import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.shared import config, store


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """A fresh empty database for every test."""
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(config, "UPLOAD_DIR", tmp_path / "uploads")
    store.init_db()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def seeded(client):
    from app.seed import seed
    seed()
    return client
