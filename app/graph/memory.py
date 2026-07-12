"""
memory.py
---------
The Memory Agent isn't a single stop in the flow -- it runs at the
start (load what we know) and the end (save what we learned) of
every request, keeping conversation summary, case entities, and
status current in Postgres.
"""

from sqlalchemy import text
from db.database import SessionLocal
from graph.state import GraphState


def load_case_context(case_id: str) -> dict:
    """Called before the graph runs, to hydrate state with history."""
    db = SessionLocal()
    try:
        row = db.execute(
            text("SELECT entities, status, risk_level FROM cases WHERE id = :id"),
            {"id": case_id},
        ).fetchone()
        if not row:
            return {"extracted_entities": {}, "conversation_summary": ""}
        return {"extracted_entities": row.entities or {}}
    finally:
        db.close()


def save_case_context(state: GraphState) -> None:
    """Called after the graph finishes a step, to persist what changed."""
    db = SessionLocal()
    try:
        db.execute(
            text(
                """
                UPDATE cases
                SET entities = :entities,
                    risk_level = :risk_level,
                    updated_at = now()
                WHERE id = :case_id
                """
            ),
            {
                "entities": state.get("extracted_entities") or {},
                "risk_level": state.get("risk_level") or "low",
                "case_id": state["case_id"],
            },
        )
        db.commit()
    finally:
        db.close()


def memory_node(state: GraphState) -> dict:
    """
    LangGraph node version, for when you want memory hydration to be
    an explicit step in the graph rather than called before/after.
    TODO: also update `sessions.summary` here using an LLM call that
    condenses the conversation so far.
    """
    context = load_case_context(state["case_id"])
    return context
