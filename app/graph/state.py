"""
state.py
--------
Defines GraphState -- the single object that flows through every
node in the graph. Think of it as a clipboard: the Supervisor
writes the route decision, the Retrieval Agent adds evidence,
the Compliance Agent adds a safety verdict, and so on. Nobody
erases what came before; everyone just adds their piece.

This is what LangGraph persists to Postgres via the checkpointer,
which is exactly what makes "pause here, resume tomorrow" possible.
"""

from typing import TypedDict, List, Optional
from typing_extensions import Annotated
from operator import add


class GraphState(TypedDict):
    # --- input ---
    user_query: str
    session_id: str
    case_id: str

    # --- Supervisor Agent writes this ---
    route: Optional[str]          # e.g. "rag_investigation" | "tool_assisted" | "guardrailed"
    risk_level: Optional[str]     # "low" | "medium" | "high"

    # --- Retrieval Agent writes this ---
    # Annotated + add means: each node APPENDS to this list instead
    # of overwriting it, so evidence collected earlier isn't lost.
    retrieved_chunks: Annotated[List[dict], add]

    # --- Tool Execution Agent writes this ---
    tool_results: Annotated[List[dict], add]

    # --- Compliance Agent writes this ---
    compliance_flag: Optional[str]     # None | "blocked" | "redacted" | "ok"
    compliance_reason: Optional[str]

    # --- Approval Agent writes this ---
    requires_approval: bool
    approval_status: Optional[str]     # "pending" | "approved" | "rejected"

    # --- Memory Agent writes this ---
    conversation_summary: Optional[str]
    extracted_entities: Optional[dict]

    # --- Response Composer writes this ---
    final_answer: Optional[str]
