"""Compare chunking: uv run python -m experiments.chunking_comparison"""

from evaluation.common import answerable_questions, average, print_table, score
from experiments.common import cosine, make_chunks, rank

K = 3


def fixed(size: int, overlap: int):
    step = size - overlap
    return lambda text: [text[i : i + size] for i in range(0, len(text), step)]


def recursive(size: int, overlap: int):
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)
    return splitter.split_text


def main() -> None:
    from app.ai.embeddings import GeminiEmbeddings

    configs = {
        "fixed 150": fixed(150, 0),
        "fixed 150, overlap 40": fixed(150, 40),
        "recursive 150": recursive(150, 0),
        "recursive 150, overlap 40": recursive(150, 40),
        "recursive 1000, overlap 150": recursive(1000, 150),
    }
    embeddings = GeminiEmbeddings()
    questions = answerable_questions()
    queries = [embeddings.embed_query(item["question"]) for item in questions]

    table = []
    for name, split in configs.items():
        chunks = make_chunks(split)
        vectors = embeddings.embed_documents([chunk["content"] for chunk in chunks])
        rows = []
        for question, query in zip(questions, queries, strict=True):
            order = rank([cosine(query, vector) for vector in vectors])[:K]
            results = [chunks[i] for i in order]
            size = sum(len(item["content"]) for item in results)
            rows.append({**score(results, question), "context chars": size})
        table.append({"chunking": name, "chunks": len(chunks), **average(rows)})

    print_table(table)


if __name__ == "__main__":
    main()