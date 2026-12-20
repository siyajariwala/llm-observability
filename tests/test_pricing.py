import pytest
from server.pricing import compute_cost


def test_known_model_cost():
    # 74 in, 76 out on gpt-oss-20b = about $0.00002835
    assert compute_cost("openai/gpt-oss-20b", 74, 76) == pytest.approx(0.00002835)


def test_unknown_model_returns_none():
    assert compute_cost("some-new-model", 100, 100) is None