"""A simulated model with token counts, prices and latency, so cost labs run offline.

PRICES are made-up round numbers in the usual shape: a big model costs far more than a
small one, and output tokens cost more than input tokens. Check your provider's real page.
"""
import random

PRICES = {"big": (2.50, 10.00), "small": (0.10, 0.40)}   # dollars per 1 million tokens: in, out
SPEED = {"big": (500, 20), "small": (200, 5)}           # ms to start, ms per output token


def count_tokens(text):
    return round(len(text.split()) * 1.3)               # about 1.3 tokens per English word


def cost(model, in_tokens, out_tokens):
    p_in, p_out = PRICES[model]
    return (in_tokens * p_in + out_tokens * p_out) / 1_000_000


class SimModel:
    def __init__(self, seed=0):
        self.rng = random.Random(seed)

    def chat(self, messages, model="big", max_tokens=None, words=60, **_):
        in_t = sum(count_tokens(m["content"]) for m in messages)
        n = round(words * self.rng.uniform(0.6, 1.6))     # answers vary in length
        if max_tokens:
            n = min(n, int(max_tokens / 1.3))
        text = " ".join(["word"] * n)
        out_t = count_tokens(text)
        start, per_token = SPEED[model]
        ms = (start + in_t * 0.05 + out_t * per_token) * self.rng.lognormvariate(0, 0.3)
        return {"text": text, "in_tokens": in_t, "out_tokens": out_t, "ms": round(ms),
                "model": model}
