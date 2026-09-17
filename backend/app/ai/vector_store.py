import uuid
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.ai.embeddings import GeminiEmbeddings
from app.core.config import settings
from app.services.pdf_processing import Chunk

COLLECTION_NAME = "knowledgehub_documents"


@lru_cache
def get_vector_store() -> Chroma:
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=GeminiEmbeddings(),
        persist_directory=settings.chroma_dir,
        collection_metadata={"hnsw:space": "cosine"},
    )


def add_chunks(document_id: uuid.UUID, filename: str, chunks: list[Chunk]) -> None:
    get_vector_store().add_texts(
        texts=[chunk.content for chunk in chunks],
        metadatas=[
            {
                "document_id": str(document_id),
                "filename": filename,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
            }
            for chunk in chunks
        ],
        ids=[f"{document_id}_{chunk.chunk_index}" for chunk in chunks],
    )


def delete_chunks(document_id: uuid.UUID) -> None:
    store = get_vector_store()
    ids = store.get(where={"document_id": str(document_id)})["ids"]
    if ids:
        store.delete(ids=ids)


def search(
    query: str, k: int, document_ids: list[uuid.UUID] | None = None
) -> list[tuple[Document, float]]:
    """Return the k closest chunks with their cosine distance (lower is closer)."""
    where = None
    if document_ids:
        where = {"document_id": {"$in": [str(item) for item in document_ids]}}
    return get_vector_store().similarity_search_with_score(query, k=k, filter=where)