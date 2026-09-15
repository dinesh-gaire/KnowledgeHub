from types import SimpleNamespace

from app.ai.embeddings import GeminiEmbeddings
from app.services.pdf_processing import clean_text, extract_pages, split_pages


def test_clean_text():
    assert clean_text("  Hello \t  world\x00\n\n\n\nBye  ") == "Hello world\n\nBye"


def test_extract_and_split_keep_page_numbers(make_pdf):
    pages = extract_pages(make_pdf(["First page", "Second page"]))
    chunks = split_pages(pages)

    assert [chunk.page_number for chunk in chunks] == [1, 2]
    assert [chunk.chunk_index for chunk in chunks] == [0, 1]
    assert "Second page" in chunks[1].content


def test_each_text_gets_its_own_vector():
    sent = []

    def embed_content(model, contents, config):
        sent.extend(content.parts[0].text for content in contents)
        return SimpleNamespace(
            embeddings=[SimpleNamespace(values=[0.1]) for _ in contents]
        )

    embeddings = GeminiEmbeddings()
    embeddings.client = SimpleNamespace(
        models=SimpleNamespace(embed_content=embed_content)
    )

    assert len(embeddings.embed_documents(["one", "two"])) == 2
    assert sent == ["title: none | text: one", "title: none | text: two"]