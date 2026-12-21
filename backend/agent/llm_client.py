from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from typing import Any

from google import genai
from google.genai import types

from backend.core.config import settings
from backend.tools.registry import TOOL_SCHEMAS


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]
    raw_part: Any = None


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw_content: Any = None


def build_gemini_tools() -> list[types.Tool]:
    """Convert internal TOOL_SCHEMAS into official google-genai Tool declarations."""
    declarations: list[types.FunctionDeclaration] = []

    for schema in TOOL_SCHEMAS:
        params = schema.get("parameters", {})
        properties: dict[str, types.Schema] = {}

        for prop_name, prop_def in params.get("properties", {}).items():
            prop_type = prop_def.get("type", "STRING").upper()
            properties[prop_name] = types.Schema(
                type=prop_type,
                description=prop_def.get("description", ""),
            )

        declarations.append(
            types.FunctionDeclaration(
                name=schema["name"],
                description=schema.get("description", ""),
                parameters=types.Schema(
                    type="OBJECT",
                    properties=properties,
                    required=params.get("required", []),
                ),
            )
        )

    return [types.Tool(function_declarations=declarations)]


class GeminiClient:
    """Wrapper around the official google-genai SDK with native function calling."""

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not configured.")
        self.client = genai.Client(api_key=self.api_key)
        self.tools = build_gemini_tools()

    def generate(
        self,
        contents: list[types.Content],
        system_instruction: str,
    ) -> LLMResponse:
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=self.tools,
            temperature=0,
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=config,
        )

        tool_calls: list[ToolCall] = []
        text_parts: list[str] = []
        raw_content: types.Content | None = None

        candidates = getattr(response, "candidates", None) or []
        if candidates:
            content = getattr(candidates[0], "content", None)
            raw_content = content
            parts = getattr(content, "parts", None) or []
            for part in parts:
                fn_call = getattr(part, "function_call", None)
                if fn_call is not None and getattr(fn_call, "name", None):
                    args = dict(getattr(fn_call, "args", None) or {})
                    call_id = getattr(fn_call, "id", None) or f"call_{uuid.uuid4().hex[:8]}"
                    tool_calls.append(
                        ToolCall(
                            id=call_id,
                            name=fn_call.name,
                            arguments=args,
                            raw_part=part,
                        )
                    )
                part_text = getattr(part, "text", None)
                if part_text:
                    text_parts.append(part_text)

        if not text_parts and not tool_calls:
            fallback_text = getattr(response, "text", None)
            if fallback_text:
                text_parts.append(fallback_text)

        return LLMResponse(
            text="".join(text_parts).strip(),
            tool_calls=tool_calls,
            raw_content=raw_content,
        )


class MockLLMClient:
    """Offline LLM provider simulating native tool calls and multi-step responses."""

    def __init__(self) -> None:
        self.tools = build_gemini_tools()

    def generate(
        self,
        contents: list[Any],
        system_instruction: str,  # noqa: ARG002
    ) -> LLMResponse:
        tool_results = self._extract_tool_results(contents)
        if tool_results:
            return LLMResponse(text=self._format_final_answer(tool_results))

        user_prompt = self._extract_last_user_text(contents)
        lower = user_prompt.lower()

        tool_calls: list[ToolCall] = []
        wants_add = any(k in lower for k in ("add ", "remind", "create a task", "save a task", "note:"))
        wants_list = any(k in lower for k in ("list", "show", "current tasks", "all tasks", "my tasks"))

        if wants_add:
            title = self._extract_task_title(user_prompt)
            tool_calls.append(
                ToolCall(
                    id=f"mock_{uuid.uuid4().hex[:8]}",
                    name="add_task",
                    arguments={"title": title},
                )
            )

        if wants_list:
            tool_calls.append(
                ToolCall(
                    id=f"mock_{uuid.uuid4().hex[:8]}",
                    name="list_tasks",
                    arguments={},
                )
            )

        if tool_calls:
            return LLMResponse(
                tool_calls=tool_calls,
                raw_content={"role": "model", "tool_calls": tool_calls},
            )

        if "python" in lower:
            return LLMResponse(
                text="Python is a high-level, interpreted programming language known for readability and broad ecosystem support."
            )

        return LLMResponse(
            text=f"Mock response: received '{user_prompt}'. No tool call was needed."
        )

    @staticmethod
    def _extract_last_user_text(contents: list[Any]) -> str:
        for item in reversed(contents):
            if isinstance(item, types.Content) and item.role == "user":
                parts = item.parts or []
                texts = [p.text for p in parts if getattr(p, "text", None)]
                if texts:
                    return " ".join(texts)
            elif isinstance(item, dict) and item.get("role") == "user":
                return str(item.get("content", ""))
        return ""

    @staticmethod
    def _extract_tool_results(contents: list[Any]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for item in contents:
            if isinstance(item, dict) and item.get("role") == "tool_results":
                results.extend(item.get("results", []))
            elif isinstance(item, types.Content):
                for part in item.parts or []:
                    fn_resp = getattr(part, "function_response", None)
                    if fn_resp is not None:
                        results.append(
                            {
                                "name": getattr(fn_resp, "name", "tool"),
                                "response": getattr(fn_resp, "response", {}),
                            }
                        )
        return results

    @staticmethod
    def _extract_task_title(prompt: str) -> str:
        cleaned = re.sub(
            r"^(?:please\s+)?(?:remind me to|add a task to|add task|create a task to|save a task to)\s+",
            "",
            prompt.strip(),
            flags=re.IGNORECASE,
        )
        cleaned = re.split(
            r"\s+(?:and\s+(?:list|show|display)|,\s*(?:list|show|display))",
            cleaned,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0].strip(" .")
        return (cleaned or prompt.strip())[:200]

    @staticmethod
    def _format_final_answer(tool_results: list[dict[str, Any]]) -> str:
        lines: list[str] = []
        for entry in tool_results:
            name = entry.get("name", "tool")
            payload = entry.get("response", {})
            if name == "add_task":
                if payload.get("success"):
                    task = payload.get("task", {})
                    lines.append(f"Task saved: '{task.get('title', '')}' (ID: {task.get('id', '')}).")
                else:
                    lines.append(f"Could not add task: {payload.get('error', 'unknown error')}.")
            elif name == "list_tasks":
                if payload.get("success"):
                    tasks = payload.get("tasks", [])
                    if not tasks:
                        lines.append("You currently have no saved tasks.")
                    else:
                        formatted = ", ".join(
                            f"[{t.get('id')}] {t.get('title')}" for t in tasks
                        )
                        lines.append(f"Current tasks ({len(tasks)}): {formatted}.")
                else:
                    lines.append(f"Could not list tasks: {payload.get('error', 'unknown error')}.")
        return " ".join(lines) if lines else "Completed tool execution."


def get_llm_client() -> GeminiClient | MockLLMClient:
    provider = (settings.LLM_PROVIDER or "mock").strip().lower()
    if provider == "mock":
        return MockLLMClient()
    if provider == "gemini":
        return GeminiClient()
    raise ValueError(f"Unsupported LLM_PROVIDER: '{settings.LLM_PROVIDER}'. Use 'mock' or 'gemini'.")