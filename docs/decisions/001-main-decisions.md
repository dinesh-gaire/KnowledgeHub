# Main engineering decisions

| Decision | Reason |
|---|---|
| RAG, not fine-tuning | Documents change without retraining a model |
| Modular monolith | One deployable app is enough at this size |
| Background tasks, no queue | Uploads return quickly without extra infrastructure |
| ChromaDB for chunks, PostgreSQL for metadata | No duplicate copies of chunk data |
| Page-by-page chunking | Every citation has exactly one page number |
| Plain RAG for chat, agent only for multi-step requests | Easier to test and control |
| Agent tools are read-only and limited | A bad model decision cannot delete data |
| Hybrid search and reranking stay experiments | Adopt them only if measurements justify it |