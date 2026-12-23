"""Insert fake traces into the LOCAL database so the dashboard has data to show."""
import os
import random
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import psycopg
from server.pricing import compute_cost

DATABASE_URL = os.getenv("DATABASE_URL", "dbname=llm_observability")
MODEL = "openai/gpt-oss-20b"

# (question, answer, verdict, reason)
EXAMPLES = [
    ("Is there anything required for returning a product?",
     "Items must be returned within 30 days with the original receipt.",
     "supported", "Matches the 30 day and receipt rules in the policy."),
    ("How long do refunds take?",
     "Refunds are processed within 5 to 7 business days.",
     "supported", "The policy states 5 to 7 business days."),
    ("Can I return a gift?",
     "Yes, gifts can be returned for store credit with a gift receipt.",
     "supported", "Policy allows gift returns for store credit."),
    ("Do you ship internationally?",
     "Yes, we ship to over 50 countries with free customs handling.",
     "unsupported", "The policy never mentions international shipping or customs."),
    ("What is the warranty period?",
     "All products come with a lifetime warranty.",
     "unsupported", "The policy says 1 year, not lifetime."),
    ("Can I return opened software?",
     "Opened software cannot be returned.",
     "supported", "Policy excludes opened software."),
    ("Do you price match?",
     "I don't know, the policy doesn't cover price matching.",
     "supported", "Honest 'I don't know' and the topic is not in the policy."),
    ("Is shipping free?",
     "Shipping is free on all orders over $25.",
     "unsupported", "The policy's free shipping threshold is $50."),
    ("How do I start a return?",
     "Contact support with your order number to get a return label.",
     "supported", "Matches the return process in the policy."),
    ("Can I exchange an item for a different size?",
     "Yes, exchanges are free within 30 days.",
     "supported", "Policy allows exchanges within 30 days."),
    ("Do you offer student discounts?",
     "Students get 20% off with a valid .edu email.",
     "unsupported", "No student discount appears in the policy."),
    ("What payment methods do you accept?",
     None, None, None),  # not checked (no context)
]


def main():
    now = datetime.now(timezone.utc)
    with psycopg.connect(DATABASE_URL) as conn:
        for i, (q, a, verdict, reason) in enumerate(EXAMPLES):
            if a is None:
                a = "We accept all major credit cards and PayPal."
            tokens_in = random.randint(150, 260)
            tokens_out = random.randint(30, 160)
            latency = round(random.uniform(0.3, 1.8), 2)
            cost = compute_cost(MODEL, tokens_in, tokens_out)
            created = now - timedelta(hours=random.randint(1, 72), minutes=random.randint(0, 59))
            conn.execute(
                """
                INSERT INTO traces
                  (created_at, prompt, context, response, model, latency_s,
                   tokens_in, tokens_out, cost_usd, check_verdict, check_reason)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (created, q, "(seeded sample)" if verdict else None, a, MODEL,
                 latency, tokens_in, tokens_out, cost, verdict, reason),
            )
    print(f"Inserted {len(EXAMPLES)} fake traces into {DATABASE_URL}")


if __name__ == "__main__":
    main()