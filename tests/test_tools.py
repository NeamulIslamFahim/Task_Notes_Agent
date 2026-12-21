import json
import pytest

from backend.storage import task_store
from backend.tools.registry import execute_tool
from backend.tools.task_tools import add_task, list_tasks


@pytest.fixture(autouse=True)
def isolated_task_store(tmp_path, monkeypatch):
    storage_file = tmp_path / "tasks.json"
    monkeypatch.setattr(task_store, "TASKS_FILE", storage_file, raising=False)
    monkeypatch.setattr(task_store, "STORAGE_PATH", storage_file, raising=False)
    if hasattr(task_store, "settings"):
        monkeypatch.setattr(task_store.settings, "TASKS_FILE", str(storage_file), raising=False)
    yield storage_file


def test_list_tasks_empty():
    result = list_tasks()
    assert result["success"] is True
    assert result["tasks"] == []


def test_add_and_list_single_task():
    created = add_task("Review the PR at 4 PM")
    assert created["success"] is True
    assert created["task"]["title"] == "Review the PR at 4 PM"

    listed = list_tasks()
    assert listed["success"] is True
    assert len(listed["tasks"]) == 1
    assert listed["tasks"][0]["title"] == "Review the PR at 4 PM"


def test_add_multiple_tasks_and_persistence(isolated_task_store):
    add_task("Task one")
    add_task("Task two")

    assert isolated_task_store.exists()
    raw = json.loads(isolated_task_store.read_text(encoding="utf-8"))
    tasks = raw.get("tasks", raw) if isinstance(raw, dict) else raw
    assert len(tasks) == 2

    listed = list_tasks()
    assert len(listed["tasks"]) == 2


def test_add_task_empty_title_rejected():
    result = add_task("   ")
    assert result["success"] is False


def test_execute_tool_invalid_title_type():
    result = execute_tool("add_task", {"title": 12345})
    assert result["success"] is False


def test_execute_tool_unknown_tool():
    result = execute_tool("delete_everything", {})
    assert result["success"] is False