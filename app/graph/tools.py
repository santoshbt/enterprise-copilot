"""
tools.py
--------
The Tool Execution Agent's job: call an internal "tool" (a Python
function acting like an API), validate what comes back, and retry
on failure. The handout requires at least 5 tools -- here are 5
stubs to start from. Each one should eventually hit a real table
or a real external API.
"""

from pydantic import BaseModel
from graph.state import GraphState


# --- 1. Schemas: every tool's input gets validated before it runs ---
class TicketLookupInput(BaseModel):
    ticket_id: str


class PolicyLookupInput(BaseModel):
    policy_name: str


class OrgLookupInput(BaseModel):
    employee_name: str


class ApprovalSubmitInput(BaseModel):
    case_id: str
    action_summary: str


class NotificationInput(BaseModel):
    recipient: str
    message: str


# --- 2. Tool implementations (stubs -- replace bodies with real logic) ---
def ticket_lookup(input: TicketLookupInput) -> dict:
    # TODO: query your ticketing system / a tickets table
    return {"ticket_id": input.ticket_id, "status": "unknown", "note": "TODO: implement"}


def policy_lookup(input: PolicyLookupInput) -> dict:
    # TODO: query the documents table for a policy by name
    return {"policy_name": input.policy_name, "summary": "TODO: implement"}


def org_lookup(input: OrgLookupInput) -> dict:
    # TODO: query an org_directory synthetic document
    return {"employee_name": input.employee_name, "manager": "TODO: implement"}


def submit_approval(input: ApprovalSubmitInput) -> dict:
    # TODO: insert a row into the approvals table (see approval.py)
    return {"case_id": input.case_id, "status": "submitted"}


def send_notification(input: NotificationInput) -> dict:
    # TODO: send an email / Slack message / just log it for the demo
    return {"recipient": input.recipient, "sent": True}


TOOL_REGISTRY = {
    "ticket_lookup": (ticket_lookup, TicketLookupInput),
    "policy_lookup": (policy_lookup, PolicyLookupInput),
    "org_lookup": (org_lookup, OrgLookupInput),
    "submit_approval": (submit_approval, ApprovalSubmitInput),
    "send_notification": (send_notification, NotificationInput),
}


def call_tool(tool_name: str, raw_input: dict, retries: int = 2) -> dict:
    """
    Central place all tool calls go through: validates input against
    the pydantic schema, retries on failure, and always returns a
    structured result (never raises an unhandled exception).
    """
    if tool_name not in TOOL_REGISTRY:
        return {"error": f"unknown tool: {tool_name}"}

    func, schema = TOOL_REGISTRY[tool_name]
    last_error = None
    for attempt in range(retries + 1):
        try:
            validated = schema(**raw_input)
            return {"tool": tool_name, "result": func(validated), "attempt": attempt + 1}
        except Exception as e:  # noqa: BLE001
            last_error = str(e)
    return {"tool": tool_name, "error": last_error, "attempts": retries + 1}


def tool_execution_node(state: GraphState) -> dict:
    """
    LangGraph node. TODO: replace this stub call with logic that
    decides WHICH tool to call based on state["user_query"] --
    typically another small LLM call, or a rule-based router like
    supervisor.py, if the request routed here.
    """
    result = call_tool("policy_lookup", {"policy_name": "refund_policy"})
    return {"tool_results": [result]}
