from fastapi.testclient import TestClient

from backend.main import app
from backend.storage import task_store

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_tasks_endpoint(tmp_path, monkeypatch):
    storage_file = tmp_path / "tasks.json"
    monkeypatch.setattr(task_store, "TASKS_FILE", storage_file, raising=False)
    monkeypatch.setattr(task_store, "STORAGE_PATH", storage_file, raising=False)

    response = client.get("/tasks")
    assert response.status_code == 200
    assert "tasks" in response.json()


def test_chat_endpoint_valid(tmp_path, monkeypatch):
    storage_file = tmp_path / "tasks.json"
    monkeypatch.setattr(task_store, "TASKS_FILE", storage_file, raising=False)
    monkeypatch.setattr(task_store, "STORAGE_PATH", storage_file, raising=False)

    response = client.post(
        "/chat",
        json={"message": "Remind me to review the PR at 4 PM and list my current tasks."},
    )
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert isinstance(data["trace"], list)
    assert len(data["trace"]) == 2


def test_chat_endpoint_empty_message():
    response = client.post("/chat", json={"message": "   "})
    assert response.status_code == 422


def test_chat_endpoint_invalid_payload():
    response = client.post("/chat", json={})
    assert response.status_code == 422