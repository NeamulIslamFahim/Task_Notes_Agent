from backend.agent.agent import run_agent
from backend.agent.llm_client import LLMResponse, MockLLMClient, ToolCall
from backend.storage import task_store


class _DirectClient:
    def generate(self, contents, system_instruction):  # noqa: ARG002
        return LLMResponse(text="Python is a programming language.")


class _SingleToolClient:
    def __init__(self):
        self.calls = 0

    def generate(self, contents, system_instruction):  # noqa: ARG002
        self.calls += 1
        if self.calls == 1:
            return LLMResponse(
                tool_calls=[ToolCall(id="1", name="add_task", arguments={"title": "Write tests"})]
            )
        return LLMResponse(text="Added task: Write tests.")


class _MultiToolClient:
    def __init__(self):
        self.calls = 0

    def generate(self, contents, system_instruction):  # noqa: ARG002
        self.calls += 1
        if self.calls == 1:
            return LLMResponse(
                tool_calls=[
                    ToolCall(id="1", name="add_task", arguments={"title": "Prepare report"}),
                    ToolCall(id="2", name="list_tasks", arguments={}),
                ]
            )
        return LLMResponse(text="Report added and tasks listed.")


class _ErrorToolClient:
    def __init__(self):
        self.calls = 0

    def generate(self, contents, system_instruction):  # noqa: ARG002
        self.calls += 1
        if self.calls == 1:
            return LLMResponse(
                tool_calls=[ToolCall(id="1", name="unknown_tool", arguments={})]
            )
        return LLMResponse(text="Handled tool error.")


class _InfiniteLoopClient:
    def generate(self, contents, system_instruction):  # noqa: ARG002
        return LLMResponse(
            tool_calls=[ToolCall(id="loop", name="list_tasks", arguments={})]
        )


def test_empty_prompt():
    result = run_agent("   ", llm_client=_DirectClient())
    assert result["trace"] == []
    assert "non-empty" in result["answer"].lower()


def test_direct_response_no_tools():
    result = run_agent("What is Python?", llm_client=_DirectClient())
    assert result["answer"] == "Python is a programming language."
    assert result["trace"] == []


def test_single_tool_execution(tmp_path, monkeypatch):
    storage_file = tmp_path / "tasks.json"
    monkeypatch.setattr(task_store, "TASKS_FILE", storage_file, raising=False)
    monkeypatch.setattr(task_store, "STORAGE_PATH", storage_file, raising=False)

    result = run_agent("Add a task to write tests", llm_client=_SingleToolClient())
    assert len(result["trace"]) == 1
    assert result["trace"][0]["tool"] == "add_task"
    assert result["trace"][0]["result"]["success"] is True


def test_multiple_tool_executions(tmp_path, monkeypatch):
    storage_file = tmp_path / "tasks.json"
    monkeypatch.setattr(task_store, "TASKS_FILE", storage_file, raising=False)
    monkeypatch.setattr(task_store, "STORAGE_PATH", storage_file, raising=False)

    result = run_agent("Add report and list tasks", llm_client=_MultiToolClient())
    assert len(result["trace"]) == 2
    assert [t["tool"] for t in result["trace"]] == ["add_task", "list_tasks"]


def test_tool_error_handled_without_crash():
    result = run_agent("Run bad tool", llm_client=_ErrorToolClient())
    assert len(result["trace"]) == 1
    assert result["trace"][0]["result"]["success"] is False
    assert result["answer"] == "Handled tool error."


def test_max_four_steps_limit(tmp_path, monkeypatch):
    storage_file = tmp_path / "tasks.json"
    monkeypatch.setattr(task_store, "TASKS_FILE", storage_file, raising=False)
    monkeypatch.setattr(task_store, "STORAGE_PATH", storage_file, raising=False)

    result = run_agent("Loop forever", llm_client=_InfiniteLoopClient(), max_steps=4)
    assert len(result["trace"]) == 4


def test_mock_provider_workflow(tmp_path, monkeypatch):
    storage_file = tmp_path / "tasks.json"
    monkeypatch.setattr(task_store, "TASKS_FILE", storage_file, raising=False)
    monkeypatch.setattr(task_store, "STORAGE_PATH", storage_file, raising=False)

    result = run_agent(
        "Remind me to review the PR at 4 PM and list my current tasks.",
        llm_client=MockLLMClient(),
    )
    assert len(result["trace"]) == 2
    assert result["answer"]