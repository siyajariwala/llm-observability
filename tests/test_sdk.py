from types import SimpleNamespace
import tracer


def make_fake_response():
    # Looks like a Groq response, with no real API call
    return SimpleNamespace(
        model="fake-model",
        choices=[SimpleNamespace(message=SimpleNamespace(content="Hello!"))],
        usage=SimpleNamespace(prompt_tokens=10, completion_tokens=20),
    )


def test_watch_builds_trace_and_returns_response(monkeypatch):
    sent = []
    monkeypatch.setattr(tracer, "send_trace", sent.append)  # capture instead of sending

    @tracer.watch
    def fake_call(question, context=None):
        return make_fake_response()

    result = fake_call("Say hi")

    assert result.choices[0].message.content == "Hello!"  # original response untouched
    assert len(sent) == 1
    assert sent[0]["prompt"] == "Say hi"
    assert sent[0]["tokens_in"] == 10
    assert sent[0]["tokens_out"] == 20
    assert sent[0]["model"] == "fake-model"


def test_send_trace_survives_dead_server(monkeypatch):
    # Port 9 has nothing listening, so the connection is refused
    monkeypatch.setattr(tracer, "SERVER_URL", "http://127.0.0.1:9/traces")
    tracer.send_trace({"prompt": "x"})  # passes if it doesn't raise