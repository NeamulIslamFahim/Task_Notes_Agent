from typing import Any

from pydantic import BaseModel, Field


class TraceStep(BaseModel):
    step: int = Field(..., ge=1)
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    answer: str
    trace: list[TraceStep] = Field(default_factory=list)


class TaskItem(BaseModel):
    id: str
    title: str
    created_at: str | None = None


class TasksResponse(BaseModel):
    tasks: list[dict[str, Any]] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str = "ok"
    provider: str
    model: str