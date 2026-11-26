"""Unit tests. Run with: pytest -v"""
import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture()
def client(tmp_path, monkeypatch):
    # Use a fresh temporary database for every test
    monkeypatch.setattr(main, "DB_PATH", str(tmp_path / "test.db"))
    main.init_db()
    return TestClient(main.app)


def make(client, **overrides):
    body = {"title": "Write docs", "due_date": "2026-12-01", "priority": "high"}
    body.update(overrides)
    return client.post("/api/v1/tasks", json=body)


def test_create_task(client):
    r = make(client)
    assert r.status_code == 201
    data = r.json()
    assert data["id"] == 1 and data["title"] == "Write docs"
    assert data["status"] == "todo"  # default


def test_list_and_get_task(client):
    make(client)
    assert len(client.get("/api/v1/tasks").json()) == 1
    r = client.get("/api/v1/tasks/1")
    assert r.status_code == 200 and r.json()["priority"] == "high"


def test_update_task(client):
    make(client)
    r = client.put("/api/v1/tasks/1", json={"title": "Done!", "status": "done"})
    assert r.status_code == 200
    assert r.json()["status"] == "done"


def test_delete_task(client):
    make(client)
    assert client.delete("/api/v1/tasks/1").status_code == 204
    assert client.get("/api/v1/tasks/1").status_code == 404


def test_get_missing_task_returns_404(client):
    r = client.get("/api/v1/tasks/999")
    assert r.status_code == 404
    assert "not found" in r.json()["detail"]


def test_invalid_body_returns_400(client):
    assert client.post("/api/v1/tasks", json={"title": ""}).status_code == 400
    assert make(client, priority="urgent").status_code == 400
