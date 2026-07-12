"""
embed_and_store.py
-------------------
The final pipeline stage: takes cleaned content (Enron emails,
synthetic docs), chunks it, embeds each chunk with OpenAI, and
writes it into documents + document_chunks in Postgres.

This is the script your submission's "dataset prep" deliverable
should point to -- it's the concrete proof that raw data becomes
retrievable content.

Run with:  python data_pipeline/embed_and_store.py
"""

import json
import sys
import os
import glob

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "app"))

from openai import OpenAI
from sqlalchemy import text
from db.database import SessionLocal  # noqa: E402  (path append above)
from config import settings  # noqa: E402

client = OpenAI(api_key=settings.openai_api_key)

CHUNK_SIZE_CHARS = 1500
CHUNK_OVERLAP_CHARS = 200


def chunk_text(content: str) -> list[str]:
    """
    Simple fixed-window chunker with overlap. Good enough for Enron
    emails (mostly unstructured). For synthetic policy docs with
    real headers, consider a structure-aware chunker instead
    (e.g. split on markdown headers first, then window within each
    section).
    """
    chunks = []
    start = 0
    while start < len(content):
        end = start + CHUNK_SIZE_CHARS
        chunks.append(content[start:end])
        start = end - CHUNK_OVERLAP_CHARS
    return [c for c in chunks if c.strip()]


def embed_texts(texts: list[str]) -> list[list[float]]:
    response = client.embeddings.create(model=settings.embedding_model, input=texts)
    return [item.embedding for item in response.data]


def store_document(db, title: str, source_type: str, department: str, sensitivity: str, source_path: str, content: str):
    doc_id = db.execute(
        text(
            """
            INSERT INTO documents (title, source_type, department, sensitivity, source_path)
            VALUES (:title, :source_type, :department, :sensitivity, :source_path)
            RETURNING id
            """
        ),
        {
            "title": title,
            "source_type": source_type,
            "department": department,
            "sensitivity": sensitivity,
            "source_path": source_path,
        },
    ).fetchone().id

    chunks = chunk_text(content)
    if not chunks:
        return

    embeddings = embed_texts(chunks)

    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        db.execute(
            text(
                """
                INSERT INTO document_chunks (document_id, chunk_text, chunk_index, metadata, embedding)
                VALUES (:document_id, :chunk_text, :chunk_index, :metadata, :embedding)
                """
            ),
            {
                "document_id": doc_id,
                "chunk_text": chunk,
                "chunk_index": i,
                "metadata": json.dumps({"department": department, "sensitivity": sensitivity}),
                "embedding": str(embedding),
            },
        )


def load_synthetic_docs(db, folder: str = "synthetic_docs"):
    for path in glob.glob(f"{folder}/*.md"):
        with open(path) as f:
            content = f.read()
        title = os.path.basename(path).replace(".md", "").replace("_", " ").title()
        store_document(
            db,
            title=title,
            source_type="synthetic_policy",
            department="general",  # TODO: tag properly per document
            sensitivity="internal",
            source_path=path,
            content=content,
        )
        print(f"Stored synthetic doc: {title}")


def load_enron(db, jsonl_path: str = "data_pipeline/enron_clean.jsonl"):
    if not os.path.exists(jsonl_path):
        print(f"Skipping Enron -- {jsonl_path} not found. Run load_enron.py first.")
        return
    with open(jsonl_path) as f:
        for line in f:
            record = json.loads(line)
            store_document(
                db,
                title=record["subject"] or "(no subject)",
                source_type="enron_email",
                department=record["department"],
                sensitivity=record["sensitivity"],
                source_path=record["folder_path"],
                content=record["content"],
            )


def main():
    db = SessionLocal()
    try:
        load_synthetic_docs(db)
        load_enron(db)
        db.commit()
        print("Done.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
