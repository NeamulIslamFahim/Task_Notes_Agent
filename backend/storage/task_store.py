import json
from pathlib import Path
from threading import Lock

STORAGE_FILE = Path(__file__).parent / "tasks.json"

_file_lock = Lock()


def _parse_tasks_payload(raw_data: object) -> list[dict]:
    """Accept either a list of tasks or legacy {'tasks': [...]} wrapper."""
    if isinstance(raw_data, list):
        return raw_data
    if isinstance(raw_data, dict) and isinstance(raw_data.get("tasks"), list):
        return raw_data["tasks"]
    raise ValueError("Invalid task storage format.")


def _write_tasks_atomic(tasks: list[dict]) -> None:
    """Write tasks as UTF-8 JSON without BOM."""
    STORAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(tasks, indent=4, ensure_ascii=False)
    temp_file = STORAGE_FILE.with_suffix(".json.tmp")
    temp_file.write_text(payload, encoding="utf-8")
    temp_file.replace(STORAGE_FILE)


def initialize_storage() -> None:
    """Create the JSON storage file if it doesn't exist."""
    with _file_lock:
        STORAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        if not STORAGE_FILE.exists():
            _write_tasks_atomic([])


def get_all_tasks() -> list[dict]:
    """Retrieve all saved tasks."""
    initialize_storage()

    with _file_lock:
        try:
            raw_text = STORAGE_FILE.read_text(encoding="utf-8-sig")
            if not raw_text.strip():
                _write_tasks_atomic([])
                return []

            raw_data = json.loads(raw_text)
            return _parse_tasks_payload(raw_data)

        except (json.JSONDecodeError, OSError, ValueError) as error:
            raise RuntimeError(
                f"Unable to read task storage: {error}"
            ) from error


def save_task(title: str) -> dict:
    """Save a new task to JSON storage."""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Task title cannot be empty.")

    cleaned_title = title.strip()
    if len(cleaned_title) > 200:
        raise ValueError("Task title cannot exceed 200 characters.")

    initialize_storage()

    with _file_lock:
        try:
            raw_text = STORAGE_FILE.read_text(encoding="utf-8-sig")
            raw_data = json.loads(raw_text) if raw_text.strip() else []
            tasks = list(_parse_tasks_payload(raw_data))

            numeric_ids = [
                task["id"]
                for task in tasks
                if isinstance(task, dict) and isinstance(task.get("id"), int)
            ]
            task_id = max(numeric_ids, default=0) + 1

            new_task = {
                "id": task_id,
                "title": cleaned_title,
            }

            tasks.append(new_task)
            _write_tasks_atomic(tasks)
            return new_task

        except (json.JSONDecodeError, OSError, ValueError) as error:
            raise RuntimeError(
                f"Unable to save task: {error}"
            ) from error