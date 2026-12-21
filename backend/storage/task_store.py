import json
from pathlib import Path
from threading import Lock

STORAGE_FILE = Path(__file__).parent / "tasks.json"

_file_lock = Lock()

def initialize_storage():
    """Create the JSON storage file if it doesn't exist."""
    with _file_lock:
        STORAGE_FILE.parent.mkdir(parents=True, exist_ok=True)

        if not STORAGE_FILE.exists():
            STORAGE_FILE.write_text(
                json.dumps([], indent=4),
                encoding="utf-8"
            )

def get_all_tasks():
    """Retrieve all saved tasks."""
    initialize_storage()

    with _file_lock:
        try:
            with open(STORAGE_FILE, "r", encoding="utf-8") as file:
                tasks = json.load(file)

            if not isinstance(tasks, list):
                raise ValueError("Invalid task storage format.")

            return tasks

        except (json.JSONDecodeError, OSError, ValueError) as error:
            raise RuntimeError(
                f"Unable to read task storage: {error}"
            ) from error

def save_task(title: str):
    """Save a new task to JSON storage."""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Task title cannot be empty.")

    title = title.strip()

    if len(title) > 200:
        raise ValueError("Task title cannot exceed 200 characters.")

    initialize_storage()

    with _file_lock:
        try:
            with open(STORAGE_FILE, "r", encoding="utf-8") as file:
                tasks = json.load(file)

            if not isinstance(tasks, list):
                raise ValueError("Invalid task storage format.")

            task_id = max(
                (task.get("id", 0) for task in tasks),
                default=0
            ) + 1

            new_task = {
                "id": task_id,
                "title": title
            }

            tasks.append(new_task)

            with open(STORAGE_FILE, "w", encoding="utf-8") as file:
                json.dump(tasks, file, indent=4, ensure_ascii=False)

            return new_task

        except (json.JSONDecodeError, OSError, ValueError) as error:
            raise RuntimeError(
                f"Unable to save task: {error}"
            ) from error