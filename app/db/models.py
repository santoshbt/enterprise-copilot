"""
models.py
---------
Python classes that mirror the tables created in init.sql.
This lets you write `db.query(Case).filter(...)` instead of
raw SQL strings everywhere in your application code.

NOTE: init.sql is what actually CREATES the tables when Postgres
first starts. These classes just describe those same tables so
SQLAlchemy can read/write them in Python. Keep the two in sync.
"""

import uuid
from datetime import datetime

from sqlalchemy import Column, String, Text, ForeignKey, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID
from pgvector.sqlalchemy import Vector

from db.database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(Text, nullable=False)
    source_type = Column(Text, nullable=False)
    department = Column(Text)
    sensitivity = Column(Text, default="internal")
    source_path = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"))
    chunk_text = Column(Text, nullable=False)
    chunk_index = Column(String)
    metadata_ = Column("metadata", JSON, default=dict)
    # 1536 must match the embedding model in config.py
    embedding = Column(Vector(1536))
    created_at = Column(DateTime, default=datetime.utcnow)


class SessionModel(Base):
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Text, nullable=False)
    summary = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class Case(Base):
    __tablename__ = "cases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id"))
    status = Column(Text, default="open")  # open | pending_approval | approved | rejected | closed
    entities = Column(JSON, default=dict)
    risk_level = Column(Text, default="low")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class Approval(Base):
    __tablename__ = "approvals"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id"))
    action_summary = Column(Text, nullable=False)
    decision = Column(Text, default="pending")  # pending | approved | rejected
    decided_by = Column(Text)
    decided_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
