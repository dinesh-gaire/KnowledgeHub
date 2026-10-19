"""Shared helpers for the evaluation and experiment scripts."""

import json
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
DATASETS = ROOT / "evaluation" / "datasets"


def load_documents() -> dict[str, list[str]]:
    """Sample documents as {filename: [text of page 1, page 2, ...]}."""
    return json.loads((DATASETS / "sample_documents.json").read_text("utf-8"))


def load_questions() -> list[dict]:
    return json.loads((DATASETS / "questions.json").read_text("utf-8"))


def answerable_questions() -> list[dict]:
    return [item for item in load_questions() if item["document"]]


def index_sample_documents() -> None:
    """Index the samples into a temporary store, using the app's own pipeline."""
    from app.ai.vector_store import add_chunks, get_vector_store
    from app.core.config import settings
    from app.services.pdf_processing import split_pages

    settings.chroma_dir = tempfile.mkdtemp()  # never touches your real data
    get_vector_store.cache_clear()
    for filename, pages in load_documents().items():
        add_chunks(uuid.uuid4(), filename, split_pages(pages))


def score(results: list[dict], question: dict) -> dict:
    """Compare retrieved chunks (best first) with the expected page and facts."""
    pages = [(item["filename"], item["page_number"]) for item in results]
    expected = (question["document"], question["page"])
    rank = pages.index(expected) + 1 if expected in pages else 0
    context = " ".join(item["content"] for item in results).lower()
    facts = question["facts"]
    return {
        "hit@1": float(rank == 1),
        "hit@k": float(rank > 0),
        "mrr": 1 / rank if rank else 0.0,
        "recall": sum(fact.lower() in context for fact in facts) / len(facts),
    }


def average(rows: list[dict]) -> dict:
    return {key: sum(row[key] for row in rows) / len(rows) for key in rows[0]}


def print_table(rows: list[dict]) -> None:
    """Print rows as a Markdown table, ready to paste into docs/evaluation.md."""
    headers = list(rows[0])
    print("| " + " | ".join(headers) + " |")
    print("|" + "---|" * len(headers))
    for row in rows:
        cells = [f"{v:.2f}" if isinstance(v, float) else str(v) for v in row.values()]
        print("| " + " | ".join(cells) + " |")