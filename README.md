# KnowledgeHub AI

An AI research assistant for your own documents. Upload PDFs, ask questions and get answers with page-level citations. You can also compare documents, extract structured information and generate reports.

Built with FastAPI, LangChain, LangGraph, ChromaDB, PostgreSQL and the Gemini API.

## Problem

Reading many long documents to find, compare or summarize information is slow. Generic chatbots do not know your documents and can make up answers. KnowledgeHub answers only from the uploaded documents, shows where each answer came from, and says "not found" when the documents do not contain the answer.

## Features

- **Document upload**: PDF validation (file signature check, 10 MB limit), duplicate detection by checksum, background processing and reprocessing.
- **Cited chat**: ask questions over one or many documents. Every answer has `[n]` citations that point to a document and page. Invalid citations are removed, and only cited sources are returned.
- **Follow-up questions**: a question like "what about its cost?" is rewritten into a standalone query using the recent conversation.
- **Research tools**: compare 2 to 5 documents, extract structured fields from one document, summarize, and generate a report. All outputs use Pydantic structured output, and findings without a valid source are dropped.
- **Agent mode**: a LangGraph agent chooses between four read-only tools (search, summarize, compare, extract), with a limit of 5 tool calls.
- **Feedback and stats**: thumbs up/down on answers, and a stats endpoint.
- **Safety basics**: rate limiting on write endpoints, consistent error responses, and document text kept separate from instructions to reduce prompt injection.
- **Simple frontend**: plain HTML, CSS and JavaScript served by FastAPI.

## Architecture

```mermaid
flowchart LR
    UI[Frontend] --> API[FastAPI]
    API --> DB[(PostgreSQL)]
    API --> STORE[File storage: local or S3]
    API --> RAG[RAG pipeline]
    RAG --> VS[(ChromaDB)]
    RAG --> LLM[Gemini]
    API --> AGENT[LangGraph agent]
    AGENT --> RAG
```

More detail: [docs/architecture.md](docs/architecture.md)

## Tech stack

| Area | Tools |
|------|-------|
| Backend | Python 3.13, FastAPI, SQLAlchemy 2, Pydantic |
| AI | Gemini (LLM and embeddings), LangChain, LangGraph |
| Vector store | ChromaDB |
| Database | PostgreSQL 16 |
| Storage | Local disk (default), S3 backend (optional) |
| Frontend | HTML, CSS, JavaScript |
| Tooling | uv, ruff, pytest, Docker, Docker Compose |

## How RAG works here

1. **Ingest**: extract text per page with `pypdf`, then split into chunks (1000 characters, 150 overlap) that keep the page number.
2. **Embed and store**: embed each chunk with Gemini and save it in ChromaDB with document and page metadata.
3. **Retrieve**: rewrite follow-up questions, embed the query and fetch the top 5 chunks, optionally filtered by document.
4. **Answer**: send the chunks and the last 6 messages to Gemini, and ask it to answer only from the chunks with `[n]` citations.
5. **Validate**: remove citations that do not match a retrieved chunk. If no chunks are found, return "not found" without calling the LLM.

## Run locally

You need Docker and a free Gemini API key from Google AI Studio.

```bash
git clone https://github.com/dinesh-gaire/knowledgehub-ai.git
cd knowledgehub-ai
cp .env.example .env        # set GEMINI_API_KEY
docker compose up -d --build
```

Open http://localhost:8000. Health check: http://localhost:8000/health

### Development without Docker

```bash
uv sync
uv run uvicorn app.main:app --reload --app-dir backend
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## Configuration

Settings are read from `.env` (see `.env.example`).

| Variable | Purpose |
|----------|---------|
| `GEMINI_API_KEY` | Gemini API key (required) |
| `DATABASE_URL` | PostgreSQL connection string |
| `STORAGE_BACKEND` | `local` (default) or `s3` |
| `S3_BUCKET`, `AWS_REGION` | Only used when `STORAGE_BACKEND=s3` |

## Evaluation

The `evaluation/` folder has a small test set (25 answerable and 2 unanswerable questions over 4 fictional documents, one of which contains a prompt-injection attempt).

```bash
uv run python evaluation/make_sample_pdfs.py
uv run python evaluation/evaluate_retrieval.py   # hit@1, hit@k, MRR, recall
uv run python evaluation/evaluate_answers.py     # LLM-judged faithfulness and relevance
```

The `experiments/` folder compares chunk sizes, BM25 and hybrid retrieval (RRF), query rewriting, reranking, and a LangChain vs LlamaIndex build. See [docs/evaluation.md](docs/evaluation.md) and [docs/llamaindex-vs-langchain.md](docs/llamaindex-vs-langchain.md).

## Testing

```bash
uv run pytest
```

Tests use fake embeddings and a fake LLM, so they run without an API key.

## Documentation

- [Architecture](docs/architecture.md)
- [API reference](docs/api.md)
- [Evaluation](docs/evaluation.md)
- [LangChain vs LlamaIndex](docs/llamaindex-vs-langchain.md)
- [Design decisions](docs/decisions/001-main-decisions.md)

## Limitations

- No user accounts. Everyone who opens the app sees the same documents.
- Text PDFs only. Scanned PDFs need OCR, which is not included.
- Single instance. The rate limit is in memory, and ChromaDB runs inside the app.
- No database migrations yet.
- The citation check confirms a cited source exists, not that it truly supports the claim.
- The Gemini free tier may use submitted content to improve Google products, so do not upload private documents.
- The S3 storage backend is implemented but has not yet been used in a cloud deployment.
- The evaluation set is small, so treat its numbers as a rough guide.

## Roadmap

- [ ] CI with GitHub Actions (lint and tests on every push)
- [ ] Deploy to AWS (EC2, S3, CloudWatch)
- [ ] Authentication and per-user documents
- [ ] OCR for scanned PDFs
- [ ] Database migrations