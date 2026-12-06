"""A fake LLM for tests and offline labs: a test double, like in note 47.

It has the same chat() shape as llm.py, but it never calls the network.
  FakeLLM(replies=[...])      returns these replies in order (then repeats the last)
  FakeLLM(reply_fn=f)         calls f(messages) to decide the reply
  fail_rate, slow_rate        sometimes raise HTTP 429/503, or take 30 s
Time is simulated: fake.clock adds up how long calls "took", without sleeping.
"""
import random
from llm import LLMError


class FakeTimeout(LLMError):
    pass


class FakeLLM:
    def __init__(self, replies=None, reply_fn=None, fail_rate=0.0, slow_rate=0.0,
                 seed=0, ms=800):
        self.replies, self.reply_fn = list(replies or ["OK"]), reply_fn
        self.fail_rate, self.slow_rate, self.ms = fail_rate, slow_rate, ms
        self.rng = random.Random(seed)
        self.calls, self.clock = 0, 0.0

    def chat(self, messages, temperature=1.0, max_tokens=None, json_mode=False,
             timeout=60):
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        self.calls += 1
        roll = self.rng.random()
        if roll < self.fail_rate:
            self.clock += 0.2
            raise LLMError(self.rng.choice(["HTTP 429: rate limit", "HTTP 503: overloaded"]))
        took = 30.0 if roll < self.fail_rate + self.slow_rate else self.ms / 1000
        if took > timeout:
            self.clock += timeout
            raise FakeTimeout(f"timed out after {timeout} s")
        self.clock += took
        if self.reply_fn:
            text = self.reply_fn(messages)
        else:
            text = self.replies[min(self.calls - 1, len(self.replies) - 1)]
        words = sum(len(m["content"].split()) for m in messages)
        return {"text": text, "in_tokens": round(words * 1.3),
                "out_tokens": round(len(text.split()) * 1.3), "ms": round(took * 1000)}
