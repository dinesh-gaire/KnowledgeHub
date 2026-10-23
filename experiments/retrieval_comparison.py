"""Compare retrieval: uv run python -m experiments.retrieval_comparison [--llm]

--llm adds query rewriting and reranking, which call the model once per question.
"""

import argparse
import re
import time

from pydantic import BaseModel
from rank_bm25 import BM25Okapi

from evaluation.common import answerable_questions, average, print_table, score
from experiments.common import cosine, make_chunks, rank

K = 3
CANDIDATES = 10  # how many results hybrid search and reranking start from


class Ranking(BaseModel):
    best_first: list[int]


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def fuse(rankings: list[list[int]]) -> list[int]:
    """Reciprocal rank fusion: reward chunks ranked high in any of the lists."""
    totals: dict[int, float] = {}
    for ranking in rankings:
        for position, index in enumerate(ranking, start=1):
            totals[index] = totals.get(index, 0) + 1 / (60 + position)
    return sorted(totals, key=totals.get, reverse=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", action="store_true")
    parser.add_argument("--delay", type=float, default=5)
    args = parser.parse_args()

    from langchain_core.messages import HumanMessage

    from app.ai.embeddings import GeminiEmbeddings
    from app.services.llm_service import generate, generate_structured
    from app.services.pdf_processing import split_pages

    chunks = make_chunks(lambda text: [c.content for c in split_pages([text])])
    texts = [chunk["content"] for chunk in chunks]
    embeddings = GeminiEmbeddings()
    vectors = embeddings.embed_documents(texts)
    bm25 = BM25Okapi([words(text) for text in texts])

    def dense(query: str) -> list[int]:
        query_vector = embeddings.embed_query(query)
        return rank([cosine(query_vector, vector) for vector in vectors])

    def keyword(query: str) -> list[int]:
        return rank(list(bm25.get_scores(words(query))))

    def hybrid(query: str) -> list[int]:
        return fuse([dense(query)[:CANDIDATES], keyword(query)[:CANDIDATES]])

    def rewritten(query: str) -> list[int]:
        prompt = (
            "Rewrite this question as a search query, using the terms a technical "
            f"document would use. Return only the query.\n\n{query}"
        )
        return dense(generate([HumanMessage(prompt)]))

    def reranked(query: str) -> list[int]:
        candidates = dense(query)[:CANDIDATES]
        passages = "\n".join(f"{i}: {texts[i]}" for i in candidates)
        prompt = (
            "Order the passage numbers from most to least useful for the question."
            f"\n\nQuestion: {query}\n\nPassages:\n{passages}"
        )
        order = generate_structured([HumanMessage(prompt)], Ranking).best_first
        valid = [i for i in dict.fromkeys(order) if i in candidates]
        return valid + [i for i in candidates if i not in valid]

    methods = {"dense": dense, "keyword (BM25)": keyword, "hybrid": hybrid}
    if args.llm:
        methods |= {"query rewriting": rewritten, "reranking": reranked}

    table = []
    for name, search in methods.items():
        rows = []
        for question in answerable_questions():
            start = time.perf_counter()
            results = [chunks[i] for i in search(question["question"])[:K]]
            seconds = time.perf_counter() - start
            rows.append({**score(results, question), "seconds": seconds})
            if name in ("query rewriting", "reranking"):
                time.sleep(args.delay)
        table.append({"method": name, **average(rows)})

    print_table(table)


if __name__ == "__main__":
    main()