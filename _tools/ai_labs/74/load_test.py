"""Lab 1 and Lab 2: 200 member questions on a bad evening, naive vs resilient.
The fake LLM fails 15% of the time (429/503) and hangs for 30 s another 5%.
Time is simulated, so this runs in a second."""
import random
from fake_llm import FakeLLM
from llm import LLMError
from resilient import FALLBACK, ResilientLLM

COMMON = ["Do you have Dracula?", "What are your opening hours?",
          "Can I renew a book online?", "Any books like Treasure Island?"]
rng = random.Random(1)
questions = [rng.choice(COMMON) if rng.random() < 0.4 else f"Unique question {i}"
             for i in range(200)]

def report(name, fake, answered, fell_back, crashed, extra=""):
    print(f"{name}: answered {answered}, fallback {fell_back}, errors shown {crashed}, "
          f"API calls {fake.calls}, total wait {fake.clock:.0f} s, "
          f"slowest wait per question {extra}")

# --- Lab 1: the naive way: one call, default 60 s timeout, no retry, no cache.
fake = FakeLLM(reply_fn=lambda m: "An answer.", fail_rate=0.15, slow_rate=0.05, seed=3)
answered = crashed = 0
worst = 0.0
for q in questions:
    before = fake.clock
    try:
        fake.chat([{"role": "user", "content": q}], temperature=0, timeout=60)
        answered += 1
    except LLMError:
        crashed += 1
    worst = max(worst, fake.clock - before)
report("Naive    ", fake, answered, 0, crashed, f"{worst:.0f} s")

# --- Lab 2: the resilient way.
fake = FakeLLM(reply_fn=lambda m: "An answer.", fail_rate=0.15, slow_rate=0.05, seed=3)
safe = ResilientLLM(fake.chat, timeout=10, tries=3, seed=3,
                    sleep=lambda s: setattr(fake, "clock", fake.clock + s))
answered = fell_back = 0
worst = 0.0
for q in questions:
    before = fake.clock
    text = safe.ask([{"role": "user", "content": q}], temperature=0)
    fell_back += text == FALLBACK
    answered += text != FALLBACK
    worst = max(worst, fake.clock - before)
report("Resilient", fake, answered, fell_back, 0, f"{worst:.0f} s")
print(f"Cache hits: {safe.hits} of {len(questions)} questions")
