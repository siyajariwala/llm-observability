import os
import psycopg
import redis
from server.checker import check_answer

#connection to the database and redis
DATABASE_URL = os.getenv("DATABASE_URL", "dbname=llm_observability")
redis_client = redis.Redis.from_url(
    os.getenv("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True
)
CHECK_QUEUE = "check_jobs"


def process(trace_id):
    with psycopg.connect(DATABASE_URL) as conn:
        row = conn.execute(
            "SELECT context, response, prompt FROM traces WHERE id = %s", (trace_id,)
        ).fetchone()

    if row is None or not row[0]:
        print("trace", trace_id, "not found or has no context, skipping")
        return

    context, response, question = row
    result = check_answer(context, response, question=question)

    with psycopg.connect(DATABASE_URL) as conn:
        conn.execute(
            "UPDATE traces SET check_verdict = %s, check_reason = %s WHERE id = %s",
            (result["verdict"], result["reason"], trace_id),
        )
    print("trace", trace_id, "->", result["verdict"])


def main():
    print("worker waiting for jobs...")
    while True:
        _, trace_id = redis_client.blpop(CHECK_QUEUE)  # waits until a note appears
        try:
            process(int(trace_id))
        except Exception as e:
            print("failed to check trace", trace_id, ":", e)


if __name__ == "__main__":
    main()