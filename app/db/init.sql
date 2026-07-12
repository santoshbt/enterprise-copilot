-- ============================================================
-- init.sql
-- This file runs ONCE, automatically, the first time the
-- Postgres container starts (docker-compose wires this up).
-- It turns a blank Postgres database into one that understands
-- vectors (via the pgvector extension) and has all the tables
-- your app needs.
-- ============================================================

-- 1. Turn on the pgvector extension.
-- Without this line, Postgres has no idea what a "vector" column is.
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. documents table: one row per SOURCE document
-- (a policy PDF, an Enron email, a BANKING77 record group, etc.)
CREATE TABLE IF NOT EXISTS documents (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title           TEXT NOT NULL,
    source_type     TEXT NOT NULL,      -- 'synthetic_policy' | 'enron_email' | 'banking77'
    department      TEXT,
    sensitivity     TEXT DEFAULT 'internal',  -- 'public' | 'internal' | 'confidential'
    source_path     TEXT,
    created_at      TIMESTAMPTZ DEFAULT now()
);

-- 3. document_chunks table: one row per CHUNK of a document
-- This is what actually gets searched. Each chunk carries its
-- own embedding vector plus metadata copied from the parent
-- document, so we can filter without a join every time.
CREATE TABLE IF NOT EXISTS document_chunks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id     UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_text      TEXT NOT NULL,
    chunk_index     INTEGER NOT NULL,
    metadata        JSONB DEFAULT '{}',
    -- 1536 = the output size of OpenAI's text-embedding-3-small.
    -- If you switch embedding models later, this number must match.
    embedding       VECTOR(1536),
    created_at      TIMESTAMPTZ DEFAULT now()
);

-- An index so similarity search stays fast as chunks grow.
-- HNSW is the recommended default for pgvector >= 0.5.
CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding
    ON document_chunks
    USING hnsw (embedding vector_cosine_ops);

-- 4. sessions table: one row per conversation thread
CREATE TABLE IF NOT EXISTS sessions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         TEXT NOT NULL,
    summary         TEXT DEFAULT '',   -- rolling conversation summary
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

-- 5. cases table: one row per "investigation" (this is your
-- durable workflow state -- what the graph pauses and resumes against)
CREATE TABLE IF NOT EXISTS cases (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id      UUID REFERENCES sessions(id) ON DELETE CASCADE,
    status          TEXT NOT NULL DEFAULT 'open',
    -- open | pending_approval | approved | rejected | closed
    entities        JSONB DEFAULT '{}',   -- extracted names, ticket ids, dates, etc.
    risk_level      TEXT DEFAULT 'low',   -- low | medium | high
    created_at      TIMESTAMPTZ DEFAULT now(),
    updated_at      TIMESTAMPTZ DEFAULT now()
);

-- 6. approvals table: one row per approval request raised by the Approval Agent
CREATE TABLE IF NOT EXISTS approvals (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    case_id         UUID REFERENCES cases(id) ON DELETE CASCADE,
    action_summary  TEXT NOT NULL,      -- what is being asked for approval
    decision        TEXT DEFAULT 'pending',  -- pending | approved | rejected
    decided_by      TEXT,
    decided_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT now()
);
