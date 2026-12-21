from server.checker import check_answer

POLICY = """Acme Shoes Return Policy

- Unworn shoes can be returned within 30 days of purchase for a full refund.
- Returns require the original receipt and original packaging.
- Sale items are final sale and cannot be returned.
- Refunds are issued to the original payment method within 5 business days.
- Exchanges for a different size are free within 30 days."""

TESTS = {
    "good":  "Unworn shoes can be returned within 30 days with the original receipt.",
    "wrong": "You can return shoes within 90 days for a full refund.",
    "extra": "Returns within 30 days are free, and we also give a free shipping label.",
}

for name, answer in TESTS.items():
    print(name, "->", check_answer(POLICY, answer))
    print()