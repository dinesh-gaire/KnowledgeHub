# Architecture

One FastAPI application (a modular monolith) serves both the API and the web pages.

```mermaid
flowchart TD
    UI[Web pages: HTML, CSS, JavaScript] --> API[FastAPI]
    API --> ING[Ingestion]
    API --> RAG[RAG and research]
    API --> AGENT[LangGraph agent]
    AGENT --> RAG
    ING --> FILES[(S3 or local files)]
    ING --> VEC[(ChromaDB)]
    RAG --> VEC
    RAG --> LLM[Gemini API]
    ING --> LLM
    AGENT --> LLM
    API --> DB[(PostgreSQL)]
```

## Folders
| Folder | Contents |
|---|---|
| `backend/app/api` | HTTP routes |
| `backend/app/services` | Ingestion, RAG, research and agent logic |
| `backend/app/ai` | Embeddings, vector store, prompts, agent graph |
| `frontend` | Web pages |
| `evaluation`, `experiments` | Measurements and comparisons |