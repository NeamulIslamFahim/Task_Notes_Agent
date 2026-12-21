
from backend.storage.task_store import save_task, get_all_tasks

def add_task(title: str) -> dict:
    """Add a new task or reminder."""

    if not isinstance(title, str) or not title.strip():
        return {
            "success": False,
            "error": "Task title cannot be empty."
        }

    try:
        task = save_task(title)

        return {
            "success": True,
            "message": "Task saved successfully.",
            "task": task
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }

def list_tasks() -> dict:
    """Return all saved tasks."""

    try:
        tasks = get_all_tasks()

        if not tasks:
            return {
                "success": True,
                "message": "No tasks found. Your task list is empty.",
                "tasks": []
            }

        return {
            "success": True,
            "message": f"Found {len(tasks)} task(s).",
            "tasks": tasks
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error),
            "tasks": []
        }