"""
supervisor.py
-------------
The Supervisor Agent is the traffic controller. It looks at the
incoming request and decides:
  1. which path the request should take (route)
  2. how risky the request looks (risk_level)

Everything downstream depends on what this function decides, so
keep its logic simple and testable -- this is also the node you
benchmark against the BANKING77 dataset for routing accuracy.
"""

from graph.state import GraphState

# TODO: replace with a real call to your chat_model (see config.py)
# For now this is a rule-based stub so you can test the graph
# shape before wiring up the LLM call.
ROUTE_KEYWORDS = {
    "refund": "rag_investigation",
    "policy": "rag_investigation",
    "escalate": "tool_assisted",
    "ticket": "tool_assisted",
    "pii": "guardrailed",
    "confidential": "guardrailed",
}


def classify_request(query: str) -> tuple[str, str]:
    """Very small placeholder classifier. Swap this for an LLM call:

    response = client.chat.completions.create(
        model=settings.chat_model,
        messages=[
            {"role": "system", "content": SUPERVISOR_SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ],
        response_format={"type": "json_object"},
    )
    """
    lowered = query.lower()
    for keyword, route in ROUTE_KEYWORDS.items():
        if keyword in lowered:
            risk = "high" if route == "guardrailed" else "low"
            return route, risk
    return "rag_investigation", "low"  # default path


def supervisor_node(state: GraphState) -> dict:
    """
    LangGraph node function. Every node function has this shape:
    takes the full state, returns a dict of ONLY the keys it changed.
    """
    route, risk = classify_request(state["user_query"])
    return {
        "route": route,
        "risk_level": risk,
    }
