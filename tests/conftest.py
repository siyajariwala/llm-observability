import os

# Point the server at the TEST database before anything imports it.
# Assigned directly (not setdefault) so tests can never touch real data.
os.environ["DATABASE_URL"] = "dbname=llm_observability_test"
os.environ.setdefault("GROQ_API_KEY", "test-key")
import psycopg
import pytest


@pytest.fixture(autouse=True)
def clean_table():
    import server.main  # importing it creates the table if it doesn't exist
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("TRUNCATE traces RESTART IDENTITY")