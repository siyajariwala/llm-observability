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
