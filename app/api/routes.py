"""
routes.py
---------
The HTTP surface of your app. Four endpoints matching the
handout's requirements:
  - POST /chat       start or continue a conversation
  - GET  /chat/stream stream progress back to the user (SSE)
  - POST /approve     a human resolves a pending approval
  - GET  /health       for Docker/monitoring to check readiness
"""

import uuid
from fastapi import APIRouter
from pydantic import BaseModel
try:
    from langgraph.types import Command
except Exception:
    # Compatibility fallback: some langgraph versions don't export
    # `Command`. Provide a minimal replacement so the app can
    # construct a resume command object.
    class Command:
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)
        def dict(self):
            return {k: v for k, v in self.__dict__.items()}

from graph.build_graph import compiled_graph

router = APIRouter()


class ChatRequest(BaseModel):
    user_query: str
    session_id: str | None = None
    case_id: str | None = None


class ApprovalDecision(BaseModel):
    case_id: str
    decision: str  # "approved" | "rejected"


@router.get("/health")
def health():
    return {"status": "ok"}


@router.post("/chat")
def chat(payload: ChatRequest):
    """
    Runs one request through the whole graph. The `thread_id` in
    config is what LangGraph uses to know which conversation this
    belongs to -- it MUST stay the same across a pause/resume cycle.
    """
    case_id = payload.case_id or str(uuid.uuid4())
    session_id = payload.session_id or str(uuid.uuid4())

    initial_state = {
        "user_query": payload.user_query,
        "session_id": session_id,
        "case_id": case_id,
        "retrieved_chunks": [],
        "tool_results": [],
        "requires_approval": False,
    }

    config = {"configurable": {"thread_id": case_id}}
    result = compiled_graph.invoke(initial_state, config=config)

    # If the graph paused (interrupt), LangGraph puts that info
    # in result["__interrupt__"] instead of a final_answer.
    if "__interrupt__" in result:
        return {
            "status": "pending_approval",
            "case_id": case_id,
            "session_id": session_id,
            "detail": result["__interrupt__"],
        }

    return {
        "status": "complete",
        "case_id": case_id,
        "session_id": session_id,
        "answer": result.get("final_answer"),
    }


@router.post("/approve")
def approve(payload: ApprovalDecision):
    """
    Resumes a paused graph after a human makes a decision. The
    thread_id must match the case_id used when the graph paused.
    """
    config = {"configurable": {"thread_id": payload.case_id}}
    result = compiled_graph.invoke(Command(resume=payload.decision), config=config)

    return {
        "status": "complete",
        "case_id": payload.case_id,
        "answer": result.get("final_answer"),
    }


# TODO: add a GET /chat/stream endpoint using FastAPI's
# StreamingResponse + compiled_graph.stream(...) instead of
# .invoke(...) once the basic /chat flow works end to end.
