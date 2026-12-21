from types import SimpleNamespace

import pytest

from server import checker
from server.checker import check_answer, parse_verdict


@pytest.mark.parametrize("text, expected", [
    ("SUPPORTED\nall good", "supported"),
    ("UNSUPPORTED  \nwrong number", "unsupported"),  # must not be read as supported
    ("supported", "supported"),                      # case doesn't matter
    ("I think it is fine", "unclear"),               # judge ignored the format
    ("", "unclear"),                                 # empty reply
])
def test_parse_verdict(text, expected):
    assert parse_verdict(text) == expected


def fake_client(content):
    result = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])
    create = lambda **kwargs: result
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def test_check_answer_returns_verdict_and_reason(monkeypatch):
    monkeypatch.setattr(checker, "client", fake_client("UNSUPPORTED\nsays 90 days"))
    out = check_answer("policy", "answer")
    assert out["verdict"] == "unsupported"
    assert "90 days" in out["reason"]


def test_check_answer_survives_empty_reply(monkeypatch):
    monkeypatch.setattr(checker, "client", fake_client(None))
    assert check_answer("policy", "answer")["verdict"] == "unclear"