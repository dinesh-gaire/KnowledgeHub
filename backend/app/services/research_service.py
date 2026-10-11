import uuid

from sqlalchemy.orm import Session

from app.ai.prompts import RESEARCH_PROMPT
from app.ai.vector_store import get_chunks
from app.core.config import settings
from app.core.exceptions import AppError
from app.models import Document
from app.schemas.research import Comparison, Extraction, Report, Summary
from app.services.document_service import get_document
from app.services.llm_service import generate_structured
from app.services.rag_service import build_context, retrieve


def require_indexed(db: Session, document_ids: list[uuid.UUID]) -> list[Document]:
    documents = [get_document(db, document_id) for document_id in document_ids]
    for document in documents:
        if document.status != "indexed":
            raise AppError(f"{document.filename} is not indexed", status_code=409)
    return documents


def renumber(sources: list[dict]) -> list[dict]:
    return [{**item, "number": n} for n, item in enumerate(sources, start=1)]


def read_documents(documents: list[Document]) -> tuple[list[dict], bool]:
    """Load whole documents, giving each an equal share of the size limit."""
    budget = settings.max_context_chars // len(documents)
    sources: list[dict] = []
    truncated = False
    for document in documents:
        used = 0
        for chunk in get_chunks(document.id):
            used += len(chunk.page_content)
            if used > budget:
                truncated = True
                break
            sources.append(
                {
                    "document_id": chunk.metadata["document_id"],
                    "filename": chunk.metadata["filename"],
                    "page_number": chunk.metadata["page_number"],
                    "chunk_id": chunk.id,
                    "relevance_score": None,
                    "content": chunk.page_content,
                }
            )
    return renumber(sources), truncated


def run_task(task: str, sources: list[dict], schema):
    if not sources:
        raise AppError("No relevant content found", status_code=404)
    messages = RESEARCH_PROMPT.format_messages(
        task=task, context=build_context(sources)
    )
    return generate_structured(messages, schema)


def keep_supported(items: list, sources: list[dict], cited: set[int]) -> list:
    """Source validation: drop items that don't point to a real source."""
    valid = {source["number"] for source in sources}
    supported = []
    for item in items:
        item.source_numbers = sorted(valid.intersection(item.source_numbers))
        if item.source_numbers:
            cited.update(item.source_numbers)
            supported.append(item)
    return supported


def only_cited(sources: list[dict], cited: set[int]) -> list[dict]:
    return [source for source in sources if source["number"] in cited]


def compare(db: Session, document_ids: list[uuid.UUID], topic: str):
    require_indexed(db, document_ids)
    # Search each document separately, so every one of them is represented
    sources = renumber(
        [item for doc_id in document_ids for item in retrieve(topic, [doc_id])]
    )
    task = f"Compare what these documents say about: {topic}"
    result = run_task(task, sources, Comparison)

    cited: set[int] = set()
    result.common = keep_supported(result.common, sources, cited)
    result.differences = keep_supported(result.differences, sources, cited)
    result.unique = keep_supported(result.unique, sources, cited)
    return result, only_cited(sources, cited)


def extract(db: Session, document_ids: list[uuid.UUID], instruction: str):
    # Extraction needs the whole text, not only the closest passages
    sources, truncated = read_documents(require_indexed(db, document_ids))
    result = run_task(f"Extract information: {instruction}", sources, Extraction)

    cited: set[int] = set()
    result.items = keep_supported(result.items, sources, cited)
    return result, only_cited(sources, cited), truncated


def summarize(db: Session, document_id: uuid.UUID):
    sources, truncated = read_documents(require_indexed(db, [document_id]))
    result = run_task("Summarize this document", sources, Summary)

    cited: set[int] = set()
    result.key_points = keep_supported(result.key_points, sources, cited)
    return result, only_cited(sources, cited), truncated


def report(db: Session, topic: str, document_ids: list[uuid.UUID] | None):
    if document_ids:
        require_indexed(db, document_ids)
    sources = retrieve(topic, document_ids, k=settings.retrieval_k * 3)
    result = run_task(f"Write a research report about: {topic}", sources, Report)

    cited: set[int] = set()
    result.findings = keep_supported(result.findings, sources, cited)
    result.recommendations = keep_supported(result.recommendations, sources, cited)
    return result, only_cited(sources, cited)