from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

traces = []  # temporary storage in memory; Postgres will replace this later


class Trace(BaseModel):
    prompt: str
    response: str
    model: str
    latency_s: float
    tokens_in: int
    tokens_out: int


@app.post("/traces")
def receive_trace(trace: Trace):
    traces.append(trace)
    return {"status": "saved", "count": len(traces)}


@app.get("/traces")
def list_traces():
    return traces