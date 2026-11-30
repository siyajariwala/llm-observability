# LLM Observability

A lightweight tool that records what an LLM app is doing (prompts, responses,
latency, token usage) so teams can see how their AI features perform in production.

> **Status: early development.** Working end to end: an SDK decorator records
> each LLM call (prompt, response, model, latency, token usage), sends it to a
> FastAPI server, and the server stores it in PostgreSQL. Not built yet: cost
> calculation, hallucination checks, background queue, dashboard.


## The problem
Teams ship LLM features but can't see what happens after launch: slow
responses, surprise costs, and answers that may be made up. This project is
a small version of tools like Langfuse and LangSmith, built to learn how
they work inside.

## Planned architecture
SDK -> FastAPI ingestion API -> PostgreSQL
(later: Redis queue + worker for cost and hallucination checks, dashboard)

## Run it
Requires Python 3.9+, PostgreSQL, and a Groq API key.

1. Create the database: `createdb llm_observability`
2. Create a virtual environment and install dependencies:
   python3 -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
3. Create a `.env` file in the project root:
   GROQ_API_KEY=your_key_here
4. Start the server: `uvicorn server.main:app --reload`
5. In a second terminal, run the test chatbot: `python3 sdk/chatbot.py`
6. View stored traces at http://127.0.0.1:8000/traces
   
## Design decisions
See [DECISIONS.md](DECISIONS.md) (coming soon).
