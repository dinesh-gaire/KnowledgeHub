"""Check retrieval: uv run python scripts/search.py "your question" """

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.ai.vector_store import search

query = " ".join(sys.argv[1:])
if not query:
    sys.exit('Usage: uv run python scripts/search.py "your question"')

for chunk, distance in search(query, k=4):
    info = chunk.metadata
    print(f"\n{info['filename']} | page {info['page_number']} | {distance:.3f}")
    print(chunk.page_content[:300])