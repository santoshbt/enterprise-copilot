"""
composer.py
-----------
The Response Composer builds the final message shown to the user.
It reads everything earlier nodes collected (retrieved chunks, tool
results, compliance flags, approval status) and produces one
coherent, grounded answer -- or a refusal message if compliance
blocked the request.
"""

from graph.state import GraphState

# TODO: replace with a real call to your chat_model, passing
# retrieved_chunks and tool_results in as context so the model can
# cite them, e.g.:
#
# context = "\n\n".join(c["text"] for c in state["retrieved_chunks"])
# response = client.chat.completions.create(
#     model=settings.chat_model,
#     messages=[
#         {"role": "system", "content": COMPOSER_SYSTEM_PROMPT},
#         {"role": "user", "content": f"Context:\n{context}\n\nQuestion:\n{state['user_query']}"},
#     ],
# )


def composer_node(state: GraphState) -> dict:
    """LangGraph node -- the last stop before the user sees a reply."""

    if state.get("compliance_flag") == "blocked":
        return {"final_answer": "I can't help with that request. " + (state.get("compliance_reason") or "")}

    if state.get("requires_approval") and state.get("approval_status") == "rejected":
        return {"final_answer": "This action was reviewed and not approved, so it was not carried out."}

    # TODO: swap this placeholder for the real LLM-composed answer.
    evidence_count = len(state.get("retrieved_chunks", []))
    return {
        "final_answer": (
            f"[placeholder answer] Found {evidence_count} relevant document(s) "
            f"for: '{state['user_query']}'. Replace composer_node with a real "
            f"LLM call that grounds the answer in retrieved_chunks."
        )
    }
