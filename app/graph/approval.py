"""
approval.py
-----------
The Approval Agent is what makes this a "human-in-the-loop" system.
When a high-risk action is about to happen, this node:
  1. writes a row to the `approvals` table (status = pending)
  2. tells LangGraph to PAUSE the graph right here (interrupt)
  3. when a human later calls the /approve endpoint, the graph
     RESUMES from this exact point with the decision filled in

This only works because LangGraph is using a checkpointer that
saves state to Postgres -- otherwise "pause" would just mean "crash".
"""

from langgraph.types import interrupt
from sqlalchemy import text
from db.database import SessionLocal
from graph.state import GraphState


def record_pending_approval(case_id: str, action_summary: str) -> str:
    """Writes a pending row to the approvals table and returns its id."""
    db = SessionLocal()
    try:
        row = db.execute(
            text(
                """
                INSERT INTO approvals (case_id, action_summary, decision)
                VALUES (:case_id, :action_summary, 'pending')
                RETURNING id
                """
            ),
            {"case_id": case_id, "action_summary": action_summary},
        ).fetchone()
        db.commit()
        return str(row.id)
    finally:
        db.close()


def approval_node(state: GraphState) -> dict:
    """
    LangGraph node. Only pauses the graph if risk_level is high OR
    compliance flagged something. Otherwise it passes straight
    through -- not every request needs a human in the loop.
    """
    needs_approval = state.get("risk_level") == "high" or state.get("compliance_flag") == "redacted"

    if not needs_approval:
        return {"requires_approval": False, "approval_status": "approved"}

    approval_id = record_pending_approval(
        case_id=state["case_id"],
        action_summary=f"Approve action for query: {state['user_query']}",
    )

    # This is the actual pause. Execution stops here until something
    # external calls graph.invoke(Command(resume=<decision>), config=...)
    # with the same thread/case id. See api/routes.py for the resume call.
    decision = interrupt(
        {
            "approval_id": approval_id,
            "message": "This action needs manager approval before continuing.",
        }
    )

    return {"requires_approval": True, "approval_status": decision}
