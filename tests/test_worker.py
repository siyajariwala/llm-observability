import os

import psycopg

import worker.worker as w


def insert_trace(context):
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        return conn.execute(
            """
            INSERT INTO traces
                (prompt, context, response, model, latency_s, tokens_in, tokens_out)
            VALUES ('q', %s, 'a', 'm', 0.1, 1, 1)
            RETURNING id
            """,
            (context,),
        ).fetchone()[0]


def get_check(trace_id):
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        return conn.execute(
            "SELECT check_verdict, check_reason FROM traces WHERE id = %s",
            (trace_id,),
        ).fetchone()


def test_worker_saves_verdict(monkeypatch):
    monkeypatch.setattr(
        w,
        "check_answer",
        lambda c, r, question=None: {"verdict": "unsupported", "reason": "nope"},
    )
    trace_id = insert_trace("some policy")
    w.process(trace_id)
    assert get_check(trace_id) == ("unsupported", "nope")


def test_worker_passes_question_to_checker(monkeypatch):
    seen = {}

    def fake_check(context, response, question=None):
        seen["question"] = question
        return {"verdict": "supported", "reason": "ok"}

    monkeypatch.setattr(w, "check_answer", fake_check)
    trace_id = insert_trace("some policy")
    w.process(trace_id)
    assert seen["question"] == "q"   # insert_trace stores the question as 'q'


def test_worker_skips_trace_without_context(monkeypatch):
    calls = []
    monkeypatch.setattr(
        w, "check_answer", lambda c, r, question=None: calls.append(1)
    )
    trace_id = insert_trace(None)
    w.process(trace_id)
    assert calls == []                          # the checker was never called
    assert get_check(trace_id) == (None, None)  # still "not checked"


def test_worker_ignores_missing_trace(monkeypatch):
    monkeypatch.setattr(w, "check_answer", lambda c, r, question=None: None)
    w.process(999999)  # passes if it doesn't raise