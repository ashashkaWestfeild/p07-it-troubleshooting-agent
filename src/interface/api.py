"""HTTP API. Owner: Pritesh.

Run: uvicorn interface.api:app --reload
There is no authentication: run it on your own machine with synthetic users only.
"""
import sqlite3
from typing import Annotated

from fastapi import FastAPI, Path, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.factory import build_agent
from app.models import Incident, TurnResult

app = FastAPI(title="P07 IT Troubleshooting Dialogue Agent")
agent = build_agent()

ID_PATTERN = r"^[A-Za-z0-9_-]{1,40}$"
UserId = Annotated[str, Path(pattern=ID_PATTERN)]


class ChatRequest(BaseModel):
    user_id: str = Field(pattern=ID_PATTERN)
    session_id: str = Field(pattern=ID_PATTERN)
    message: str


@app.exception_handler(sqlite3.Error)
def storage_error(request: Request, error: sqlite3.Error) -> JSONResponse:
    """Report a storage failure without exposing database details."""
    return JSONResponse(status_code=503, content={"detail": "memory store unavailable"})


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/chat")
def chat(request: ChatRequest) -> TurnResult:
    return agent.handle(request.user_id, request.session_id, request.message)


@app.get("/users/{user_id}/incidents")
def incidents(user_id: UserId) -> list[Incident]:
    """Show what is remembered about a user."""
    return agent.store.find_incidents(user_id)


@app.delete("/users/{user_id}")
def forget(user_id: UserId) -> dict:
    """Delete everything stored about a user."""
    agent.store.forget_user(user_id)
    return {"forgotten": user_id}
