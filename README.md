# Enterprise Operations Copilot

A production-style multi-agent system for internal support, compliance,
and operations workflows. Built with LangGraph, FastAPI, PostgreSQL +
PGVector, and the OpenAI API.

## What's already here (skeleton)

- Full folder structure and file wiring
- Postgres schema (`app/db/init.sql`) + matching ORM models
- Docker Compose setup (`docker-compose.yml`)
- 6 agent nodes wired into one LangGraph graph
- FastAPI routes for chat, approval, and health
- Data pipeline scripts for BANKING77, Enron, and synthetic docs

## What YOU still need to fill in (search for "TODO" in the code)

1. `graph/retrieval.py` -- wire `embed_query()` to a real OpenAI call
2. `graph/supervisor.py` -- replace the keyword classifier with an LLM call
3. `graph/composer.py` -- replace the placeholder with a real LLM call
4. `graph/tools.py` -- implement the 5 tool bodies against real data
5. 24 more files in `synthetic_docs/` following the `refund_policy.md` pattern
6. Langfuse/LangSmith tracing calls in each node (see Section 6 below)
7. `api/routes.py` -- add the `/chat/stream` SSE endpoint

## First-time setup

```bash
# 1. Clone and enter the project
cd enterprise-ops-copilot

# 2. Copy the environment template and fill in your OpenAI key
cp .env.example .env
# now open .env and paste in your real OPENAI_API_KEY

# 3. Start everything with one command
docker compose up --build
```

If that command finishes without errors, visit:
- http://localhost:8000/docs -- interactive API documentation
- http://localhost:8000/health -- should return {"status": "ok"}

## How to verify each layer, in order

This is the order to build and test in -- don't skip ahead, each
layer depends on the one before it working.

### 1. Database layer
```bash
docker compose up -d db
docker exec -it ops_copilot_db psql -U copilot -d ops_copilot -c "\dt"
```
You should see all 6 tables listed (documents, document_chunks,
sessions, cases, approvals, plus LangGraph's own checkpoint tables
once you run the app once).

### 2. Data pipeline (run these OUTSIDE Docker, from your own machine)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r app/requirements.txt datasets

# Get BANKING77 routing eval data
python data_pipeline/load_banking77.py

# Get and clean Enron emails (download the corpus separately first)
python data_pipeline/load_enron.py --input /path/to/maildir --limit 500

# Chunk + embed + store everything into Postgres
# (make sure `docker compose up -d db` is running first)
python data_pipeline/embed_and_store.py
```

Verify it worked:
```bash
docker exec -it ops_copilot_db psql -U copilot -d ops_copilot \
  -c "SELECT count(*) FROM document_chunks;"
```

### 3. Application layer
```bash
docker compose up --build app
```
Test the chat endpoint:
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"user_query": "Summarize the refund policy"}'
```

### 4. Approval pause/resume
Send a request that trips risk_level=high (see ROUTE_KEYWORDS in
`graph/supervisor.py`), confirm the response has
`"status": "pending_approval"`, then resume it:
```bash
curl -X POST http://localhost:8000/approve \
  -H "Content-Type: application/json" \
  -d '{"case_id": "PASTE_CASE_ID_HERE", "decision": "approved"}'
```

### 5. Tests
```bash
pytest tests/
```

### 6. Observability
Sign up for a free Langfuse account (or use LangSmith), put the
keys in `.env`, then wrap your LLM calls with their SDK decorator
so every model call, retrieval, and tool call shows up as a trace
you can inspect in their dashboard.

## Project structure
```
enterprise-ops-copilot/
├── docker-compose.yml       # starts app + db together
├── .env.example              # copy to .env and fill in secrets
├── app/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                # FastAPI entrypoint
│   ├── config.py              # typed settings from .env
│   ├── db/
│   │   ├── init.sql           # creates tables on first startup
│   │   ├── database.py        # SQLAlchemy engine/session
│   │   └── models.py          # ORM models matching init.sql
│   ├── graph/
│   │   ├── state.py           # the shared clipboard (GraphState)
│   │   ├── supervisor.py      # routes each request
│   │   ├── retrieval.py       # PGVector similarity search
│   │   ├── tools.py           # 5 callable tools
│   │   ├── compliance.py      # PII + injection checks
│   │   ├── approval.py        # pause/resume for high-risk actions
│   │   ├── memory.py          # loads/saves case state
│   │   ├── composer.py        # builds the final answer
│   │   └── build_graph.py     # wires all nodes into one graph
│   └── api/
│       └── routes.py          # /chat, /approve, /health
├── data_pipeline/
│   ├── load_banking77.py
│   ├── load_enron.py
│   └── embed_and_store.py
├── synthetic_docs/           # 25+ markdown policy documents
└── tests/
```
