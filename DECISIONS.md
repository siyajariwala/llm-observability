# Design decisions

Each entry: what I observed, what I chose, what I rejected, and what it costs.

## 1. Token usage: record what the provider reports, never my own count

**Context.** Cost is `tokens x price`, so cost is only as good as the token counts.

**What I observed.** On Groq (`openai/gpt-oss-20b`), a two-word prompt was reported as
74 prompt tokens, and a one-line reply used 76 completion tokens, of which 58 were
reasoning tokens that never appear in the response text. Visible text alone would
have undercounted badly. (My guess is the 74 includes fixed provider formatting;
not yet confirmed.)

**Decision.** The SDK records the usage numbers the provider returns. It does not
count tokens itself.

**Rejected.** Counting words or running a local tokenizer: both only see visible
text, so they miss reasoning tokens and drift from the bill.

**Tradeoffs.** Costs match billing, but I depend on the provider returning usage.
Providers name fields differently, so other providers will need a normalization
step. Not built yet: handling responses with no usage (streaming, failed calls).

## 2. Recording lives in a decorator, in its own module

**Decision.** `@watch` (in `sdk/tracer.py`) wraps the function that makes the LLM
call. The app adds one line and contains no recording code.

**Why.** Timing, token capture and sending are identical for any LLM call, so they
belong in one reusable place. I split the Groq call into `call_groq` so the wrapper
can see the full response (including usage), not just the answer text.

**Tradeoffs.** `watch` currently expects Groq-shaped responses and a function whose
arguments are `(question, context)`. Supporting other providers and signatures
means generalizing it.

## 3. The SDK must never break the app it watches

**Decision.** Sending a trace uses a 2-second timeout inside try/except. If the server
is down, the SDK prints a warning and the app carries on. This is covered by a test.

**Tradeoffs.** Sending is still synchronous, so a slow (not dead) server can add up
to 2 seconds to a call. A background thread or queue in the SDK would fix that.The trace-building step inside `watch` is not wrapped in error handling yet, so a
provider response with no usage data would raise in the host app. Fixing it means
a small try/except around that step.

## 4. Cost is calculated in the server at ingest, from a price table

**Decision.** `server/pricing.py` holds per-model prices (per 1M tokens). The server
computes cost when a trace arrives and stores it. Unknown model: store NULL, never
an estimate.

**Why no queue for this.** It's a few multiplications, so there's nothing slow to
move off the request path.

**Tradeoffs.** Prices are hardcoded, so a price change means editing the file. Old
traces keep the cost from when they were saved, which is correct for history.

## 5. Answer checking: LLM judge in a separate worker fed by a Redis queue

**Decision.** For traces that include a source document, the server saves the trace,
pushes its id to Redis, and replies immediately. A separate worker takes the id,
asks an LLM judge whether every claim in the answer is supported by the document,
and writes `supported` / `unsupported` / `unclear` back to Postgres.

**Why a queue here (and not for cost).** The check calls an LLM and takes about a
second or more, and the chatbot shouldn't wait for it.

**Why Redis carries only the trace id.** Postgres is the source of truth. If Redis
loses a job, the trace is still safe and can be re-queued.

**Tradeoffs and honest limits.** The judge is the same model as the test chatbot, so
it may share its blind spots. It was tried on only a few hand-written examples
(correct answer, wrong number, invented extra detail) and can vary between runs.
A failed check is dropped with no retry. If the worker is off, traces wait
unchecked. Redis holds jobs in memory, so a Redis crash loses queued jobs.

## 6. Run everything in Docker Compose, on one EC2 instance, behind an API key

**Decision.** The whole system (PostgreSQL, Redis, server, worker) runs as four containers with Docker Compose. The deployment is a single EC2 instance running the same compose file. The server requires an `x-api-key` header on `/traces`.

**Why.**
- *Compose:* one command starts everything, so anyone can run the project, and the laptop setup matches the cloud one. Containers find each other by service name through environment variables, and secrets are passed from `.env`, never baked into an image.
- *One instance:* the project is a small demo. Splitting it across managed services (a managed database, a queue service, containers on a cluster) would cost more and add setup without teaching anything new here.
- *API key:* once the server is on the public internet, anyone could read traces or post fake ones. A shared key checked by a FastAPI dependency stops that with very little code. The key is compared with `secrets.compare_digest`, and if no key is configured the check is skipped so local development and tests stay simple.

**Tradeoffs.**
- A single instance has no redundancy: if it goes down, everything does.
- The deployed server uses HTTP, so the key travels unencrypted until HTTPS is added.
- One shared key cannot be revoked per user.
- The SSH firewall rule allows one IP address only. SSH and the key file are the only way in.

**What I would change at scale.** Move PostgreSQL to a managed database, put the server behind a load balancer with HTTPS, and use per-user keys or tokens.

## 7. Measure the checker with a labeled set, and give it the question

**Decision.** I evaluate the answer checker on a hand-labeled set of examples (`eval/dataset.json`), run by `eval/run_eval.py`, and the checker receives the user's question along with the policy and the answer.

**Why.**
- *Measure it:* before this, "the checker works" meant two examples. A labeled set turns that into a number, and shows where it fails. I kept the first score (22/25) as a baseline, so a change can be shown to help or not.
- *Read the reasons:* when examples missed, I read the checker's own explanation instead of guessing at prompt wording. It showed the real problem: honest "I don't know" answers were judged without knowing the question, so the checker couldn't tell whether the topic was in the policy.
- *Give it the question:* the SDK already records the question on every trace, so passing it costs nothing, and it fixed the failure. A prompt rule alone only half-fixed it (23/25).
- *Guard cases:* I added examples where the chatbot wrongly says "the policy doesn't cover that" when it does, so the fix couldn't just turn every refusal into a pass.

**Tradeoffs.**
- The set is small and I wrote it myself. Some examples were written after I knew the failure, so they test the fix but don't prove the checker handles refusals in general.
- One short policy and one model, and the same kind of model judges and answers.
- The judge is an LLM, so results can differ between runs. I plan to report a range across repeated runs.
- Groq's free plan limits requests per day, so the evaluation script saves progress after each example and stops cleanly at the limit.

**What I would change next.** A larger set built from real chatbot answers on several documents, a stronger or different judge model than the one that writes the answers, and a regular re-run when the checker prompt changes.

## 8. Dashboard: Next.js on Vercel, backend on AWS, API key kept server-side

**Decision:** The dashboard is a Next.js app deployed on Vercel. It reads traces from the FastAPI server on AWS. The page fetches data in server components, so the API key lives only in server-side environment variables.

**Why**
- **Key stays secret.** If the browser called the API directly, the key would have to ship inside the page and anyone could copy it. With server components, the browser only receives rendered HTML.
- **Right tool for each half.** The backend needs long-running processes (API, worker, Postgres, Redis), which suits a VM. The frontend is a stateless app that Vercel builds and deploys on every `git push`.
- **Less setup.** Hosting the dashboard on EC2 too would mean installing Node, running a second process, and opening another port. For a frontend that adds work and no benefit.

**Alternatives considered**
- *Dashboard on the same EC2 machine:* one place to deploy, but more manual setup and more to maintain.
- *Browser calls the API directly:* simpler code, but it exposes the API key.

**Tradeoffs and limitations**
- The dashboard has no login, so anyone with the link can read the traces. That's why the public demo only holds sample data.
- The server address uses plain HTTP, so traffic between Vercel and AWS is not encrypted. HTTPS would need a domain name and a certificate.
- The detail page finds a trace inside the latest 100 instead of calling a "get one trace" endpoint.
- Times are shown in UTC so everyone sees the same value, whatever the visitor's timezone.

**Demo data:** The live demo uses 12 generated traces plus 2 real ones, and the README says so. I did this because the real database only had a couple of rows, and a dashboard with two rows shows nothing about how it behaves with real volume.
