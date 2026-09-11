# KnowledgeHub AI

An AI-powered knowledge platform that turns documents into searchable,
contextual answers with source references, using Retrieval-Augmented Generation.

## Tech stack
Python, FastAPI, PostgreSQL, SQLAlchemy, uv, Docker

## Run locally
Requires [uv](https://docs.astral.sh/uv/) and Docker.

```bash
uv sync
cp .env.example .env
docker compose up -d db
uv run uvicorn app.main:app --reload --app-dir backend
```

API docs: http://localhost:8000/docs

## Test
```bash
uv run pytest
```

## Progress
- [x] Milestone 1: Backend foundation and database
- [ ] Milestone 2: Document ingestion
- [ ] Milestone 3: RAG with citations and conversations
- [ ] Milestone 4: Research assistant and agent
- [ ] Milestone 5: Web frontend
- [ ] Milestone 6: Evaluation, security and deployment