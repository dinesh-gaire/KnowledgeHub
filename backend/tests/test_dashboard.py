from app.services import rag_service


def test_empty_dashboard(client):
    stats = client.get("/api/v1/stats").json()

    assert stats["total_documents"] == 0
    assert stats["status"] == "empty"
    assert stats["recent_activity"] == []


def test_dashboard_counts_real_data(client, make_pdf, monkeypatch):
    monkeypatch.setattr(rag_service, "generate", lambda messages: "Yes [1].")
    data = make_pdf(["Use IAM roles"])
    files = {"file": ("guide.pdf", data, "application/pdf")}
    client.post("/api/v1/documents/upload", files=files)
    client.post("/api/v1/chat", json={"question": "Is IAM used?"})

    stats = client.get("/api/v1/stats").json()
    assert stats["indexed_documents"] == 1
    assert stats["total_queries"] == 1
    assert stats["storage_bytes"] == len(data)
    assert stats["status"] == "ready"
    texts = [event["text"] for event in stats["recent_activity"]]
    assert "Indexed guide.pdf" in texts
    assert "Asked: Is IAM used?" in texts


def test_frontend_is_served(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "js/dashboard.js" in response.text