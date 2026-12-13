from fastapi.testclient import TestClient
from server.main import app

client = TestClient(app)

GOOD_TRACE = {
    "prompt": "Say hi",
    "response": "Hello!",
    "model": "openai/gpt-oss-20b",
    "latency_s": 0.4,
    "tokens_in": 74,
    "tokens_out": 75,
}

#making a POST request to the /traces endpoint with a valid trace and checking that it is accepted and stored correctly
def test_accepts_valid_trace():
    r = client.post("/traces", json=GOOD_TRACE)
    assert r.status_code == 200

    rows = client.get("/traces").json()
    assert len(rows) == 1
    assert rows[0]["prompt"] == "Say hi"
    assert rows[0]["tokens_in"] == 74

#unpacking the dictionary and adding a new key-value pair to create a bad trace with wrong type for latency_s
def test_rejects_wrong_type():
    bad = {**GOOD_TRACE, "latency_s": "banana"}
    r = client.post("/traces", json=bad)
    assert r.status_code == 422
    assert client.get("/traces").json() == []  # nothing was saved

#if the trace is missing a required field, the server should reject it with a 422 status code
def test_rejects_missing_field():
    bad = {k: v for k, v in GOOD_TRACE.items() if k != "model"}
    r = client.post("/traces", json=bad)
    assert r.status_code == 422
    assert client.get("/traces").json() == []