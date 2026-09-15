from app.ai.vector_store import get_vector_store
from app.core.config import settings

URL = "/api/v1/documents"


def upload(client, data, filename="guide.pdf"):
    files = {"file": (filename, data, "application/pdf")}
    return client.post(f"{URL}/upload", files=files)


def test_upload_indexes_document(client, make_pdf):
    response = upload(client, make_pdf(["Use IAM roles", "Encrypt data"]))
    assert response.status_code == 202

    document = client.get(f"{URL}/{response.json()['id']}").json()
    assert document["status"] == "indexed"
    assert document["page_count"] == 2

    stored = get_vector_store().get()
    assert sorted(item["page_number"] for item in stored["metadatas"]) == [1, 2]


def test_rejects_non_pdf(client):
    assert upload(client, b"hello", "notes.txt").status_code == 415
    assert upload(client, b"hello", "fake.pdf").status_code == 415


def test_rejects_large_file(client, make_pdf, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_mb", 0)
    assert upload(client, make_pdf(["Hello"])).status_code == 413


def test_rejects_duplicate(client, make_pdf):
    data = make_pdf(["Same file"])
    upload(client, data)
    assert upload(client, data).status_code == 409


def test_pdf_without_text_fails(client, make_pdf):
    document_id = upload(client, make_pdf([""])).json()["id"]
    document = client.get(f"{URL}/{document_id}").json()

    assert document["status"] == "failed"
    assert "No text found" in document["error_message"]


def test_reprocess_does_not_duplicate_chunks(client, make_pdf):
    document_id = upload(client, make_pdf(["Hello"])).json()["id"]

    assert client.post(f"{URL}/{document_id}/reprocess").status_code == 202
    assert len(get_vector_store().get()["ids"]) == 1


def test_delete_removes_file_and_vectors(client, make_pdf):
    document_id = upload(client, make_pdf(["Hello"])).json()["id"]

    assert client.delete(f"{URL}/{document_id}").status_code == 204
    assert client.get(f"{URL}/{document_id}").status_code == 404
    assert get_vector_store().get()["ids"] == []