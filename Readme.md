# LLM Observability

A lightweight tool that records what an LLM app is doing (prompts, responses,
latency, token usage) so teams can see how their AI features perform in production.

> **Status: early development.** Working end to end: an SDK decorator records
> each LLM call (prompt, source document, response, model, latency, token
> usage), sends it to a FastAPI server, and the server calculates the cost and
> stores everything in PostgreSQL. Covered by automated tests. In progress: an
> LLM-as-judge checker (`server/checker.py`) that tests whether an answer is
> supported by its source document; it works as a standalone function but isn't
> run on traces automatically yet. Not built yet: background queue, dashboard.

## The problem
Teams ship LLM features but can't see what happens after launch: slow
responses, surprise costs, and answers that may be made up. This project is
a small version of tools like Langfuse and LangSmith, built to learn how
they work inside.

## Architecture
Working now:

```
your app + @watch  ->  FastAPI server  ->  PostgreSQL
```

Planned: Redis queue + worker (hallucination checks), dashboard.

## Run it
Requires Python 3.9+, a running PostgreSQL, and a Groq API key.

1. Create the database:
   ```
   createdb llm_observability
   ```
2. Create a virtual environment and install dependencies:
   ```
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the project root:
   ```
   GROQ_API_KEY=your_key_here
   ```
4. Start the server:
   ```
   uvicorn server.main:app --reload
   ```
5. In a second terminal (with the venv active), run the test chatbot:
   ```
   python3 sdk/chatbot.py
   ```
6. View stored traces at http://127.0.0.1:8000/traces

## Tests
```
createdb llm_observability_test
pytest
```

Covered: the server accepts valid traces and rejects invalid ones (missing
fields, wrong types); the `watch` decorator builds the right trace and returns
the original response untouched; the SDK doesn't crash when the server is down.
Server tests use a separate database so real traces are never touched; cost is calculated correctly for known models, and left empty (not guessed) for unknown ones.

Not covered: real Groq calls, slow (not just dead) servers, and concurrent requests.

## Known limitations
- The server opens a new database connection per request (no connection pool yet).
- The SDK sends each trace synchronously, so a slow server can slow the host app
  (up to a 2 second timeout).
- `watch` currently expects Groq-shaped responses and functions with a single
  `question` argument.
- Prices are hardcoded in `server/pricing.py`, so a price change means editing
  the file. Old traces keep the cost from when they were saved.
- The answer checker uses the same model as the test chatbot as its judge, was
  tried on only a few hand-written examples, and can give different verdicts on
  different runs.
