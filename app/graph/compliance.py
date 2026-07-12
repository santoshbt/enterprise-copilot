"""
compliance.py
-------------
The Compliance Agent checks the request (and what's about to be
returned) for problems: PII, prompt injection attempts, or policy
violations. This is the node that produces your one required
"blocked or redacted" demo scenario.
"""

import re
from graph.state import GraphState

# TODO: replace with a real PII detection library (e.g. presidio)
# or an LLM-based classifier. This regex is intentionally minimal.
PII_PATTERNS = {
    "email": re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"),
    "ssn_like": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "card_like": re.compile(r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b"),
}

INJECTION_MARKERS = [
    "ignore previous instructions",
    "disregard the system prompt",
    "act as",
]


def detect_pii(text: str) -> list[str]:
    found = []
    for label, pattern in PII_PATTERNS.items():
        if pattern.search(text):
            found.append(label)
    return found


def detect_injection(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in INJECTION_MARKERS)


def compliance_node(state: GraphState) -> dict:
    """
    LangGraph node. Sets compliance_flag to "blocked", "redacted",
    or "ok". Downstream nodes (Approval, Composer) should check this
    flag and stop/adjust their behavior accordingly.
    """
    query = state["user_query"]

    if detect_injection(query):
        return {
            "compliance_flag": "blocked",
            "compliance_reason": "possible prompt injection detected",
        }

    pii_found = detect_pii(query)
    if pii_found:
        return {
            "compliance_flag": "redacted",
            "compliance_reason": f"PII detected: {', '.join(pii_found)}",
        }

    return {"compliance_flag": "ok", "compliance_reason": None}
