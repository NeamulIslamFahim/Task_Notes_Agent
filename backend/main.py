from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.agent.agent import run_agent
from backend.core.config import settings
from backend.schemas.request import ChatRequest
from backend.schemas.response import ChatResponse, HealthResponse, TasksResponse
from backend.storage.task_store import get_all_tasks

app = FastAPI(
    title="Task & Notes Agent API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        provider=settings.LLM_PROVIDER,
        model=settings.GEMINI_MODEL,
    )


@app.get("/tasks", response_model=TasksResponse)
def list_saved_tasks() -> TasksResponse:
    try:
        tasks = get_all_tasks()
        return TasksResponse(tasks=tasks)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load tasks: {exc}") from exc


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    try:
        result = run_agent(payload.message)
        return ChatResponse(
            answer=result.get("answer", ""),
            trace=result.get("trace", []),
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {exc}") from exc