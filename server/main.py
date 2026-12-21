from fastapi import FastAPI
from pydantic import BaseModel
import os
import psycopg
from psycopg.rows import dict_row
from server.pricing import compute_cost
from typing import Optional

DATABASE_URL = os.getenv("DATABASE_URL", "dbname=llm_observability")
app = FastAPI()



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


init_db()

@app.post("/traces")
def receive_trace(trace: Trace):
    cost = compute_cost(trace.model, trace.tokens_in, trace.tokens_out)
    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute(
            """
            INSERT INTO traces (prompt, context, response, model, latency_s, tokens_in, tokens_out, cost_usd)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (trace.prompt, trace.context, trace.response, trace.model,
             trace.latency_s, trace.tokens_in, trace.tokens_out, cost),
        )
    return {"status": "saved"}


@app.get("/traces")
def list_traces():
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        rows = conn.execute(
            "SELECT * FROM traces ORDER BY created_at DESC LIMIT 100"
        ).fetchall()
    return rows