"""The same RAG task in LlamaIndex, in its own isolated environment.

First run: uv run python -m evaluation.make_sample_pdfs
Then:      uv run experiments/llamaindex_experiment.py
"""

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from llama_index.core import SimpleDirectoryReader, VectorStoreIndex
from llama_index.embeddings.google_genai import GoogleGenAIEmbedding
from llama_index.llms.google_genai import GoogleGenAI

ROOT = Path(__file__).resolve().parents[1]
K = 5  # same as the app


class GeminiEmbedding2(GoogleGenAIEmbedding):
    """The built-in class sends task_type, which gemini-embedding-2 doesn't use."""

    def _get_query_embedding(self, query):
        return self._embed_texts([f"task: question answering | query: {query}"])[0]

    def _get_text_embeddings(self, texts):
        return self._embed_texts([f"title: none | text: {text}" for text in texts])

    def _get_text_embedding(self, text):
        return self._get_text_embeddings([text])[0]


def main() -> None:
    load_dotenv(ROOT / ".env")
    key = os.environ["GEMINI_API_KEY"]

    # PDF loading: one LlamaIndex document per page
    documents = SimpleDirectoryReader(ROOT / "data" / "sample_pdfs").load_data()

    # Indexing
    embed_model = GeminiEmbedding2(model_name="gemini-embedding-2", api_key=key)
    index = VectorStoreIndex.from_documents(documents, embed_model=embed_model)

    llm = GoogleGenAI(model=os.getenv("LLM_MODEL", "gemini-3.8-flash"), api_key=key)
    retriever = index.as_retriever(similarity_top_k=K)
    engine = index.as_query_engine(llm=llm, similarity_top_k=K)

    questions = json.loads(
        (ROOT / "evaluation" / "datasets" / "questions.json").read_text("utf-8")
    )
    answerable = [item for item in questions if item["document"]]

    # Vector retrieval, measured like the app
    hits = 0
    for item in answerable:
        found = [
            (node.metadata["file_name"], int(node.metadata["page_label"]))
            for node in retriever.retrieve(item["question"])
        ]
        hits += (item["document"], item["page"]) in found
    print(f"hit@{K}: {hits / len(answerable):.2f}")

    # Query engine and response generation, for a few questions
    for item in answerable[:3]:
        start = time.perf_counter()
        response = engine.query(item["question"])
        print(f"\nQ: {item['question']}\nA: {response}")
        print(f"{time.perf_counter() - start:.1f}s")


if __name__ == "__main__":
    main()