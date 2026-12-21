from fastapi.testclient import TestClient
from server.main import app

client = TestClient(app)

TRACE = {
    "prompt": "hi",
    "response": "hello",
    "model": "openai/gpt-oss-20b",
    "latency_s": 0.5,
    "tokens_in": 10,
    "tokens_out": 5,
}


def test_no_key_configured_allows_requests(monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)
    assert client.post("/traces", json=TRACE).status_code == 200
    assert client.get("/traces").status_code == 200


def test_missing_key_is_rejected(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    assert client.post("/traces", json=TRACE).status_code == 401
    assert client.get("/traces").status_code == 401


def test_wrong_key_is_rejected(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    headers = {"x-api-key": "not-the-secret"}
    assert client.post("/traces", json=TRACE, headers=headers).status_code == 401
    assert client.get("/traces", headers=headers).status_code == 401


def test_right_key_is_accepted(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    headers = {"x-api-key": "secret"}
    assert client.post("/traces", json=TRACE, headers=headers).status_code == 200
    assert client.get("/traces", headers=headers).status_code == 200