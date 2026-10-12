import uuid

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import StructuredTool
from langgraph.errors import GraphRecursionError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.prompts import AGENT_SYSTEM
from app.ai.workflows import build_agent
from app.core.config import settings
from app.core.exceptions import AppError
from app.models import Document
from app.schemas.research import (
    CompareRequest,
    ExtractRequest,
    SearchInput,
    SummarizeInput,
)
from app.services import research_service
from app.services.llm_service import get_llm
from app.services.rag_service import build_context, retrieve, validate_citations


class SourceRegistry:
    """Keeps one numbering for sources across all tool calls in a request."""

    def __init__(self):
        self.sources: dict[str, dict] = {}  # chunk_id -> source

    def add(self, source: dict) -> int:
        existing = self.sources.get(source["chunk_id"])
        if existing:
            return existing["number"]
        number = len(self.sources) + 1
        self.sources[source["chunk_id"]] = {**source, "number": number}
        return number

    def cite(self, items: list, local_sources: list[dict]) -> str:
        """Write findings as text, using the request-wide source numbers."""
        numbers = {source["number"]: self.add(source) for source in local_sources}
        lines = []
        for item in items:
            text = getattr(item, "text", None) or f"{item.name}: {item.details}"
            marks = "".join(f"[{numbers[n]}]" for n in item.source_numbers)
            lines.append(f"- {text} {marks}")
        return "\n".join(lines) or "Nothing supported by the documents was found."


def build_tools(db: Session, registry: SourceRegistry) -> list[StructuredTool]:
    """The only actions the agent can take. All of them are read-only."""

    def search_documents(query: str) -> str:
        found = [
            {**source, "number": registry.add(source)} for source in retrieve(query)
        ]
        return build_context(found) or "No matching passages."

    def summarize_document(document_id: uuid.UUID) -> str:
        result, sources, _ = research_service.summarize(db, document_id)
        return f"{result.summary}\n{registry.cite(result.key_points, sources)}"

    def compare_documents(document_ids: list[uuid.UUID], comparison_topic: str) -> str:
        result, sources = research_service.compare(db, document_ids, comparison_topic)
        return "\n".join(
            f"{heading}:\n{registry.cite(items, sources)}"
            for heading, items in [
                ("Common", result.common),
                ("Differences", result.differences),
                ("Unique", result.unique),
            ]
        )

    def extract_information(document_ids: list[uuid.UUID], instruction: str) -> str:
        result, sources, _ = research_service.extract(db, document_ids, instruction)
        return registry.cite(result.items, sources)

    definitions = [
        (search_documents, SearchInput, "Find passages about a topic."),
        (summarize_document, SummarizeInput, "Summarize one document."),
        (compare_documents, CompareRequest, "Compare 2 to 5 documents on a topic."),
        (extract_information, ExtractRequest, "Extract facts from documents."),
    ]
    return [
        StructuredTool.from_function(
            func=func, name=func.__name__, args_schema=schema, description=text
        )
        for func, schema, text in definitions
    ]


def run_agent(db: Session, request: str) -> dict:
    documents = db.scalars(
        select(Document)
        .where(Document.status == "indexed")
        .order_by(Document.created_at.desc())
        .limit(50)
    ).all()
    if not documents:
        raise AppError("Upload and index a document first", status_code=409)

    listing = "\n".join(f"- {item.filename} (id: {item.id})" for item in documents)
    registry = SourceRegistry()
    agent = build_agent(get_llm(), build_tools(db, registry))
    messages = [
        SystemMessage(AGENT_SYSTEM.format(documents=listing)),
        HumanMessage(request),
    ]
    try:
        state = agent.invoke(
            {"messages": messages, "tool_log": []},
            # A hard stop in case the model never gives a final answer
            {"recursion_limit": 2 * settings.agent_max_tool_calls + 4},
        )
    except GraphRecursionError:
        raise AppError("The agent could not finish the request", 502) from None

    reply = str(state["messages"][-1].text).strip()
    if not reply:
        raise AppError("The agent returned an empty answer", status_code=502)
    answer, sources = validate_citations(reply, list(registry.sources.values()))
    return {"answer": answer, "sources": sources, "tool_calls": state["tool_log"]}