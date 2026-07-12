"""
build_graph.py
---------------
This file is the wiring diagram made real. It:
  1. creates a StateGraph using the GraphState shape from state.py
  2. adds every agent as a node
  3. draws the edges (arrows) between them, matching the diagram
  4. attaches a Postgres-backed checkpointer so pause/resume survives
     restarts
  5. compiles it into a runnable graph

Import `compiled_graph` from this file anywhere you need to run
a request through the whole system (see api/routes.py).
"""

from psycopg import Connection
from psycopg.rows import dict_row
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver

from graph.state import GraphState
from graph.supervisor import supervisor_node
from graph.retrieval import retrieval_node
from graph.tools import tool_execution_node
from graph.compliance import compliance_node
from graph.approval import approval_node
from graph.composer import composer_node
from config import settings


def route_after_supervisor(state: GraphState) -> str:
    """
    A conditional edge: looks at what the Supervisor decided and
    returns the NAME of the next node to run. This is what makes
    the graph branch, matching the fan-out in the diagram.
    """
    route = state.get("route")
    if route == "tool_assisted":
        return "tool_execution"
    if route == "guardrailed":
        return "compliance"
    return "retrieval"  # default: rag_investigation


def build_graph():
    graph = StateGraph(GraphState)

    # 1. Register every node
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("retrieval", retrieval_node)
    graph.add_node("tool_execution", tool_execution_node)
    graph.add_node("compliance", compliance_node)
    graph.add_node("approval", approval_node)
    graph.add_node("composer", composer_node)

    # 2. Wire the edges
    graph.add_edge(START, "supervisor")

    graph.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "retrieval": "retrieval",
            "tool_execution": "tool_execution",
            "compliance": "compliance",
        },
    )

    # After retrieval or tools, always pass through compliance
    graph.add_edge("retrieval", "compliance")
    graph.add_edge("tool_execution", "compliance")

    # Compliance always leads to approval (approval_node decides
    # internally whether to actually pause, see approval.py)
    graph.add_edge("compliance", "approval")
    graph.add_edge("approval", "composer")
    graph.add_edge("composer", END)

    # 3. Attach a Postgres checkpointer so state survives restarts
    # and interrupt()/resume works across separate HTTP requests.
    #
    # IMPORTANT: PostgresSaver.from_conn_string(...) is a context
    # manager that CLOSES its connection when the `with` block ends.
    # That's fine for a short script, but our FastAPI app needs this
    # connection to stay open for as long as the app runs. So instead
    # we open the connection ourselves and hand it to PostgresSaver
    # directly, keeping it alive for the whole app lifetime.
    conn = Connection.connect(
        settings.database_url,
        autocommit=True,
        prepare_threshold=0,
        row_factory=dict_row,
    )
    checkpointer = PostgresSaver(conn)
    checkpointer.setup()  # creates the checkpoint tables if they don't exist

    return graph.compile(checkpointer=checkpointer)


# Build once at import time; reuse everywhere.
compiled_graph = build_graph()