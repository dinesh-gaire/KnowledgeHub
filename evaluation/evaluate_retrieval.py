"""Measure the app's retrieval: uv run python -m evaluation.evaluate_retrieval"""

import time

from evaluation.common import (
    answerable_questions,
    average,
    index_sample_documents,
    print_table,
    score,
)


def main() -> None:
    from app.core.config import settings
    from app.services.rag_service import retrieve

    index_sample_documents()
    rows = []
    for question in answerable_questions():
        start = time.perf_counter()
        results = retrieve(question["question"])
        seconds = time.perf_counter() - start
        row = score(results, question)
        if not row["hit@k"]:
            print(f"Missed: {question['question']}")
        rows.append({**row, "seconds": seconds})

    print(f"\n{len(rows)} questions, k={settings.retrieval_k}\n")
    print_table([average(rows)])


if __name__ == "__main__":
    main()