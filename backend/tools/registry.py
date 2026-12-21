
from backend.tools.task_tools import add_task, list_tasks


TOOLS = {
    "add_task": add_task,
    "list_tasks": list_tasks
}


TOOL_SCHEMAS = [
    {
        "name": "add_task",
        "description": "Add a new task or reminder to the user's task list.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "The task or reminder title."
                }
            },
            "required": ["title"]
        }
    },
    {
        "name": "list_tasks",
        "description": "Retrieve all currently saved tasks and reminders.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
]


def execute_tool(tool_name: str, arguments: dict) -> dict:
    """Safely execute an available tool."""

    if tool_name not in TOOLS:
        return {
            "success": False,
            "error": f"Unknown tool: {tool_name}"
        }

    if not isinstance(arguments, dict):
        return {
            "success": False,
            "error": "Tool arguments must be an object."
        }

    if tool_name == "add_task":
        if set(arguments.keys()) != {"title"}:
            return {
                "success": False,
                "error": "add_task requires exactly one argument: title."
            }

        if not isinstance(arguments["title"], str):
            return {
                "success": False,
                "error": "Task title must be a string."
            }

        if not arguments["title"].strip():
            return {
                "success": False,
                "error": "Task title cannot be empty."
            }

    elif tool_name == "list_tasks":
        if arguments:
            return {
                "success": False,
                "error": "list_tasks does not accept arguments."
            }

    try:
        return TOOLS[tool_name](**arguments)

    except Exception as error:
        return {
            "success": False,
            "error": f"Tool execution failed: {str(error)}"
        }
