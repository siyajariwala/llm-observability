from fastapi import FastAPI, Depends, Header, HTTPException
import secrets
from pydantic import BaseModel
import os
import psycopg
from psycopg.rows import dict_row
from server.pricing import compute_cost
from typing import Optional
import redis

DATABASE_URL = os.getenv("DATABASE_URL", "dbname=llm_observability")
app = FastAPI()
# Redis connection
redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
# Redis queue name for checking jobs
CHECK_QUEUE = "check_jobs"
def require_api_key(x_api_key: Optional[str] = Header(default=None)):
    """Reject requests without the right key. If API_KEY isn't set, skip the check."""
    expected = os.getenv("API_KEY")
    if not expected:
        return
    if x_api_key is None or not secrets.compare_digest(
        x_api_key.encode(), expected.encode()
    ):
        raise HTTPException(status_code=401, detail="invalid or missing API key")

class Trace(BaseModel):
    prompt: str
    context: Optional[str] = None
    response: str
    model: str
    latency_s: float
    tokens_in: int
    tokens_out: int

#Postgres connection
def init_db():
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS traces (
                id SERIAL PRIMARY KEY,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                prompt TEXT NOT NULL,
                response TEXT NOT NULL,
                model TEXT NOT NULL,
                latency_s DOUBLE PRECISION NOT NULL,
                tokens_in INTEGER NOT NULL,
                tokens_out INTEGER NOT NULL
            )
        """)
        # Add the cost_usd column if it doesn't exist
        conn.execute(
            "ALTER TABLE traces ADD COLUMN IF NOT EXISTS cost_usd DOUBLE PRECISION"
        )
        # Add the context column if it doesn't exist
        conn.execute(
            "ALTER TABLE traces ADD COLUMN IF NOT EXISTS context TEXT"
        )
        # Add the check_verdict and check_reason columns if they don't exist
        conn.execute(
            "ALTER TABLE traces ADD COLUMN IF NOT EXISTS check_verdict TEXT"
        )
        conn.execute(
            "ALTER TABLE traces ADD COLUMN IF NOT EXISTS check_reason TEXT"
        )


init_db()

@app.post("/traces", dependencies=[Depends(require_api_key)])
def receive_trace(trace: Trace):
    cost = compute_cost(trace.model, trace.tokens_in, trace.tokens_out)
    with psycopg.connect(DATABASE_URL) as conn:
        row = conn.execute(
            """
            INSERT INTO traces (prompt, context, response, model, latency_s, tokens_in, tokens_out, cost_usd)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (trace.prompt, trace.context, trace.response, trace.model,
             trace.latency_s, trace.tokens_in, trace.tokens_out, cost),
        ).fetchone()
        trace_id = row[0]
         # Only traces with a source document can be checked
    if trace.context:
        try:
            redis_client.rpush(CHECK_QUEUE, trace_id)
        except redis.exceptions.RedisError:
            pass  # trace is already saved; a missed check is better than a lost trace
    return {"status": "saved", "id": trace_id}

@app.get("/traces", dependencies=[Depends(require_api_key)])
def list_traces():
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        rows = conn.execute(
            "SELECT * FROM traces ORDER BY created_at DESC LIMIT 100"
        ).fetchall()
    return rows