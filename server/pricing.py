# USD per 1 million tokens: (input price, output price)
PRICES = {
    "openai/gpt-oss-20b": (0.075, 0.30),
}


def compute_cost(model, tokens_in, tokens_out):
    prices = PRICES.get(model)
    if prices is None:
        return None  # unknown model: no guess
    in_price, out_price = prices
    return (tokens_in * in_price + tokens_out * out_price) / 1_000_000