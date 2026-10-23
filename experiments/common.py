"""A tiny in-memory index, so experiments can try settings quickly."""

import math

from evaluation.common import load_documents


def make_chunks(split) -> list[dict]:
    """Apply a splitting function to every page of every sample document."""
    return [
        {"filename": name, "page_number": number, "content": piece}
        for name, pages in load_documents().items()
        for number, text in enumerate(pages, start=1)
        for piece in split(text)
    ]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.hypot(*a) * math.hypot(*b))


def rank(scores: list[float]) -> list[int]:
    """Positions of the scores, best first."""
    return sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)