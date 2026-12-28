# LLM Observability

A lightweight tool that records what an LLM app is doing (prompts, responses,
latency, token usage) so teams can see how their AI features perform in production.

> **Status: early development.** Working end to end: an SDK decorator records
> each LLM call (prompt, source document, response, model, latency, token
> usage) and sends it to a FastAPI server, which calculates the cost and stores
> it in PostgreSQL. If the call has a source document, the server queues it and
> a background worker uses an LLM judge to check whether the answer is supported
> by that document, then saves the verdict. Covered by automated tests (except real Groq calls and the Docker setup).

## The problem
Teams ship LLM features but can't see what happens after launch: slow
responses, surprise costs, and answers that may be made up. This project is
a small version of tools like Langfuse and LangSmith, built to learn how
they work inside.

## Architecture
```
your app + @watch  ->  FastAPI server  ->  PostgreSQL
                            |
                            +-> Redis queue -> worker -> checker (LLM judge)
                                                  |
                                                  +-> verdict saved to PostgreSQL
```
Docker Compose runs all four pieces (PostgreSQL, Redis, server, worker) as separate containers. Planned: dashboard.


## Run it
### Quick start (Docker)

Requires Docker Desktop and a Groq API key.

1. Create a `.env` file in the project root:

        GROQ_API_KEY=your_key_here

2. Start everything (PostgreSQL, Redis, server, worker) with one command:

        docker compose up --build

3. In another terminal, send a test trace from the example chatbot (needs the venv from the manual setup below):

        python3 sdk/chatbot.py

4. Open http://127.0.0.1:8000/traces. The trace gets a `check_verdict` a second or two later.

Stop with `docker compose down`. Your data is kept in a Docker volume.

### Manual setup (without Docker)
Requires Python 3.9+, a running PostgreSQL, a running Redis, and a Groq API key.
1. Create the database, and install and start Redis (macOS):
   ```
   createdb llm_observability
   brew install redis && brew services start redis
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
4. Open three terminals, each with the venv active (`source venv/bin/activate`),
   and run one command in each:
   ```
   uvicorn server.main:app --reload     # terminal 1: server
   python3 -m worker.worker             # terminal 2: worker
   python3 sdk/chatbot.py               # terminal 3: sends a trace
   ```
5. View stored traces at http://127.0.0.1:8000/traces. Traces with a source
   document get a `check_verdict` (`supported`, `unsupported` or `unclear`) a
   second or two after they arrive.
   
## Live demo
The project is deployed on a single AWS EC2 instance (Ubuntu, `t3.small`) using the same `docker compose` setup as above. The firewall only allows SSH from one address and port 8000 from the internet.

`GET /traces` and `POST /traces` require an `x-api-key` header. Set `WATCH_SERVER_URL` and `WATCH_API_KEY` in your `.env` to send traces from the SDK to a deployed server. The server reads its own key from `API_KEY`. If `API_KEY` is not set, the check is skipped (handy for local development).

## Dashboard

A Next.js dashboard for browsing traces, costs and checker verdicts.

**Live:** https://llm-observability-one.vercel.app/

> The live demo shows **sample data**: 12 generated traces plus 2 real ones. It's not production traffic.

![Dashboard](docs/dashboard.png)

Click any trace to see why it was flagged: the checker's reason, the question, the answer and the source document.

![Trace detail](docs/trace-detail.png)

### What it shows
- Summary cards: trace count, total cost, average latency, and the share of checked answers flagged as unsupported
- A table of the latest 100 traces with a colored verdict badge
- A detail page per trace with the verdict, the judge's reason, the answer and the source document
- A friendly error state with a "Try again" button when the trace server is unreachable

### How it's built
- The dashboard runs on **Vercel**, and the backend (API, worker, Postgres, Redis) runs on **AWS EC2**. I split them on purpose: the frontend is easy to host on Vercel, and the backend needs long-running processes.
- Pages are Next.js **server components**. The server fetches traces using the API key, so the key stays in server-side environment variables and never reaches the browser.

### Run it locally
```bash
cd dashboard
npm install
```

Create `dashboard/.env.local`:

```
TRACES_URL=http://127.0.0.1:8000/traces
TRACES_API_KEY=your-api-key
```

Then `npm run dev` and open http://localhost:3000. To fill it with sample data, run `python3 scripts/seed_traces.py` (local database only).

### Dashboard limitations
- No login: anyone with the link can see the traces, so only sample data goes on the public demo.
- The detail page looks up a trace inside the latest 100 instead of using a "get one trace" endpoint.
- Times are shown in UTC.
- The server address is plain HTTP (see the main limitations list).

## Tests
```
createdb llm_observability_test
pytest
```

Covered: the server accepts valid traces and rejects invalid ones (missing
fields, wrong types); the `watch` decorator builds the right trace and returns
the original response untouched; the SDK doesn't crash when the server is down;
cost is calculated correctly for known models and left empty (not guessed) for
unknown ones. Server tests use a separate database so real traces are never
touched. The worker saves the checker's verdict, skips traces with no source document, and ignores a job whose trace is missing. The checker's verdict parsing is tested, and so is the checker with a fake model client.

Not covered: real Groq calls from the checker, the Docker setup (checked by hand, not by automated tests), slow (not just dead) servers, and concurrent requests.

## Checker evaluation
How accurate is the answer checker? I wrote 25 labeled examples (a question, an answer, and the verdict I think is correct) about a fake return policy: correct answers, wrong numbers, contradictions, invented extras, honest "I don't know" answers, and false "the policy doesn't say" answers. Then I ran the checker on all of them.

    python3 eval/run_eval.py          # uses 1 Groq request per example
    python3 eval/run_eval.py --fresh  # ignore saved progress and start over

| Version of the checker | Result |
|---|---|
| Sees the policy and the answer only | 22/25 |
| Plus a rule for "I don't know" answers | 23/25 |
| Plus the question passed to the checker | FILL IN after the full run |

What I found: the first version marked honest "I don't know" answers as unsupported. Adding a rule helped only partly. The real cause was that the checker never saw the question, so it couldn't tell whether the topic was in the policy. Passing the question in fixed it.

Caveats: 25 examples is small, I wrote them myself, some were written after I knew the failure, the policy is short, and the same model checks its own kind of answers. Groq results can vary between runs.

## Known limitations
- The server opens a new database connection per request (no connection pool yet).
- The SDK sends each trace synchronously, so a slow server can slow the host app
  (up to a 2 second timeout).
- `watch` currently expects Groq-shaped responses and functions with a single
  `question` argument.
- Prices are hardcoded in `server/pricing.py`, so a price change means editing
  the file. Old traces keep the cost from when they were saved.
- The answer checker uses the same model as the test chatbot, was tried on only
  a few hand-written examples, and can give different verdicts on different runs.
- A failed check (for example, Groq is down) is dropped with no retry.
- If the worker isn't running, traces wait unchecked in the queue. Redis keeps
  jobs in memory, so a Redis crash loses queued jobs (the traces themselves stay
  safe in PostgreSQL).
- `watch` builds the trace outside the error handling. If a provider response has
  no usage data (for example a streaming or failed call), it would raise an error
  in the host app. Only a dead or slow server is handled safely today.
- The deployed server uses plain HTTP, so the API key is sent unencrypted. HTTPS needs a domain name and a certificate, which isn't set up yet.
- There is one shared API key. It can't be limited per user or revoked for one user without changing it for everyone.
- A wrong or missing key on the SDK side is not reported to the host app: the server answers with an error and the SDK drops that trace silently.
- The server's address changes if the instance is stopped and started, because there is no fixed (Elastic) IP yet.
- The SSH firewall rule allows only one IP address, so connecting from a different network means updating the rule.

  ## Design Decision
  See [DECISIONS.md](DECISIONS.md).
