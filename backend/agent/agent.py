from __future__ import annotations

from typing import Any

from google.genai import types

from backend.agent.llm_client import GeminiClient, LLMResponse, MockLLMClient, get_llm_client
from backend.agent.prompts import SYSTEM_INSTRUCTION
from backend.core.config import settings
from backend.tools.registry import execute_tool


def run_agent(
    user_message: str,
    llm_client: GeminiClient | MockLLMClient | None = None,
    max_steps: int | None = None,
) -> dict[str, Any]:
    """Execute the manual agent loop with native function calling and trace recording."""
    if not isinstance(user_message, str) or not user_message.strip():
        return {
            "answer": "Please enter a non-empty message.",
            "trace": [],
        }

    client = llm_client or get_llm_client()
    step_limit = max_steps if max_steps is not None else max(1, min(settings.MAX_STEPS, 4))
    is_gemini = isinstance(client, GeminiClient)

    contents: list[Any]
    if is_gemini:
        contents = [
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_message.strip())],
            )
        ]
    else:
        contents = [{"role": "user", "content": user_message.strip()}]

    trace: list[dict[str, Any]] = []
    step_counter = 0
    final_answer = ""

    for _ in range(step_limit):
        try:
            response: LLMResponse = client.generate(
                contents=contents,
                system_instruction=SYSTEM_INSTRUCTION,
            )
        except Exception as exc:
            return {
                "answer": f"LLM error: {exc}",
                "trace": trace,
            }

        if not response.tool_calls:
            final_answer = response.text or "No response generated."
            break

        if is_gemini:
            if response.raw_content is not None:
                contents.append(response.raw_content)
            else:
                model_parts = [
                    types.Part.from_function_call(name=tc.name, args=tc.arguments)
                    for tc in response.tool_calls
                ]
                contents.append(types.Content(role="model", parts=model_parts))
        else:
            if response.raw_content is not None:
                contents.append(response.raw_content)

        function_response_parts: list[types.Part] = []
        mock_results: list[dict[str, Any]] = []

        for call in response.tool_calls:
            step_counter += 1
            try:
                result = execute_tool(call.name, call.arguments)
            except Exception as exc:
                result = {"success": False, "error": str(exc)}

            trace.append(
                {
                    "step": step_counter,
                    "tool": call.name,
                    "arguments": call.arguments,
                    "result": result,
                }
            )

            if is_gemini:
                function_response_parts.append(
                    types.Part.from_function_response(
                        name=call.name,
                        response=result if isinstance(result, dict) else {"result": result},
                    )
                )
            else:
                mock_results.append({"name": call.name, "response": result})

        if is_gemini:
            contents.append(types.Content(role="user", parts=function_response_parts))
        else:
            contents.append({"role": "tool_results", "results": mock_results})
    else:
        final_answer = (
            response.text
            if "response" in locals() and response.text
            else f"Stopped after reaching the maximum of {step_limit} agent steps."
        )

    return {
        "answer": final_answer,
        "trace": trace,
    }