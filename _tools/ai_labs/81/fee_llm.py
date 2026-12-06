"""Lab 1, part 2 (needs your API key): ask the LLM to work out the fee itself."""
import random
import llm
from fees import late_fee

POLICY = open("policies.md", encoding="utf-8").read()
rng = random.Random(1)
right, spent_ms, tokens = 0, 0, 0
cases = [(rng.choice([3, 9, 18, 24, 26, 31, 47, 88]), rng.random() < 0.25) for _ in range(20)]
for days, child in cases:
    who = "a children's book" if child else "a novel"
    r = llm.chat([{"role": "system", "content": POLICY},
                  {"role": "user", "content": f"I returned {who} {days} days late. "
                   "How much do I owe? Reply with only the amount in dollars, like 1.40"}],
                 temperature=0)
    spent_ms, tokens = spent_ms + r["ms"], tokens + r["in_tokens"] + r["out_tokens"]
    try:
        ok = round(float(r["text"].strip().lstrip("$")) * 100) == late_fee(days, child)
    except ValueError:
        ok = False
    right += ok
    print(f"{days:>3} days, {who:<17} model: {r['text'].strip():<8} rule: "
          f"{late_fee(days, child) / 100:.2f}  {'ok' if ok else 'WRONG'}")
print(f"\n{right}/20 right, {spent_ms / 20:.0f} ms and {tokens // 20} tokens per answer")
