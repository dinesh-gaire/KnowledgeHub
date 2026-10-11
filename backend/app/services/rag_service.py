import re
import uuid
from dataclasses import dataclass

from app.ai.prompts import ANSWER_PROMPT, NOT_FOUND, REWRITE_PROMPT
from app.ai.vector_store import search
from app.core.config import settings
from app.models import Message
from app.services.llm_service import generate

# Matches [1] and also [1, 2]
CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


@dataclass
class RagAnswer:
    answer: str
    sources: list[dict]  # only the sources the answer cites
    retrieval_count: int
    search_query: str


def rewrite_question(question: str, history: list[Message]) -> str:
    """Turn a follow-up such as "What are its limits?" into a full question."""
    if not history:
        return question
    transcript = "\n".join(f"{item.role}: {item.content[:500]}" for item in history)
    return generate(
        REWRITE_PROMPT.format_messages(history=transcript, question=question)
    )


def retrieve(
    query: str, document_ids: list[uuid.UUID] | None = None, k: int | None = None
) -> list[dict]:
    results = search(query, k=k or settings.retrieval_k, document_ids=document_ids)
    return [
        {
            "number": number,
            "document_id": chunk.metadata["document_id"],
            "filename": chunk.metadata["filename"],
            "page_number": chunk.metadata["page_number"],
            "chunk_id": chunk.id,
            "relevance_score": round(1 - distance, 3),  # cosine similarity
            "content": chunk.page_content,
        }
        for number, (chunk, distance) in enumerate(results, start=1)
    ]


def build_context(sources: list[dict]) -> str:
    return "\n\n".join(
        f"[{item['number']}] ({item['filename']}, page {item['page_number']})\n"
        f"{item['content']}"
        for item in sources
    )


def validate_citations(answer: str, sources: list[dict]) -> tuple[str, list[dict]]:
    """Drop citation numbers that match no source and keep only cited sources."""
    valid = {item["number"] for item in sources}
    cited: set[int] = set()

    def keep_valid(match: re.Match) -> str:
        numbers = [int(n) for n in re.findall(r"\d+", match.group(1))]
        numbers = [n for n in numbers if n in valid]
        cited.update(numbers)
        return "".join(f"[{n}]" for n in numbers)

    answer = CITATION.sub(keep_valid, answer)
    return answer, [item for item in sources if item["number"] in cited]


def answer_question(
    question: str,
    history: list[Message],
    document_ids: list[uuid.UUID] | None = None,
) -> RagAnswer:
    query = rewrite_question(question, history)
    sources = retrieve(query, document_ids)
    if not sources:  # nothing to ground an answer on, so don't call the model
        return RagAnswer(NOT_FOUND, [], 0, query)

    reply = generate(
        ANSWER_PROMPT.format_messages(context=build_context(sources), question=query)
    )
    if NOT_FOUND in reply:
        return RagAnswer(NOT_FOUND, [], len(sources), query)

    answer, cited = validate_citations(reply, sources)
    return RagAnswer(answer, cited, len(sources), query)