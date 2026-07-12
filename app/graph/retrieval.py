"""
retrieval.py
------------
The Retrieval Agent turns the user's question into an embedding
vector, asks Postgres/PGVector "which chunks look most similar to
this?", and hands the results back as evidence for a grounded answer.
"""

from sqlalchemy import text
from db.database import SessionLocal
from graph.state import GraphState

# TODO: import your OpenAI client and call it for real embeddings, e.g.:
from openai import OpenAI
from config import settings
client = OpenAI(api_key=settings.openai_api_key)

def embed_query(query: str) -> list[float]:
    response = client.embeddings.create(
        model=settings.embedding_model, input=query
    )
    return response.data[0].embedding


def embed_query(query: str) -> list[float]:
    """Placeholder -- returns a fake vector so the graph shape
    can be tested before OpenAI is wired in. Replace with a real
    embedding call (1536 floats for text-embedding-3-small)."""
    raise NotImplementedError("Wire this up to the OpenAI embeddings API")


def similarity_search(query_vector: list[float], top_k: int = 5, department: str | None = None) -> list[dict]:
    """
    Runs a cosine-similarity search against document_chunks.
    The <=> operator is pgvector's cosine-distance operator --
    smaller distance means more similar.
    """
    db = SessionLocal()
    try:
        sql = """
            SELECT dc.id, dc.chunk_text, dc.metadata, d.title, d.department,
                   dc.embedding <=> :query_vector AS distance
            FROM document_chunks dc
            JOIN documents d ON d.id = dc.document_id
            WHERE (:department IS NULL OR d.department = :department)
            ORDER BY distance ASC
            LIMIT :top_k
        """
        rows = db.execute(
            text(sql),
            {"query_vector": str(query_vector), "department": department, "top_k": top_k},
        ).fetchall()
        return [
            {
                "chunk_id": str(row.id),
                "text": row.chunk_text,
                "title": row.title,
                "department": row.department,
                "distance": float(row.distance),
            }
            for row in rows
        ]
    finally:
        db.close()


def retrieval_node(state: GraphState) -> dict:
    """LangGraph node: only runs meaningfully once embed_query is wired up."""
    query_vector = embed_query(state["user_query"])
    chunks = similarity_search(query_vector, top_k=5)
    return {"retrieved_chunks": chunks}
