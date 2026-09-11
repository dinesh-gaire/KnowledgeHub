def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready(client):
    assert client.get("/ready").status_code == 200


def test_lists_start_empty(client):
    assert client.get("/api/v1/documents").json() == []
    assert client.get("/api/v1/conversations").json() == []


def test_errors_have_one_format(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"error": {"message": "Not Found"}}