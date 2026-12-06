---
title: Cost, Latency and AI Observability
tags: [ai-engineering, cost, latency, observability, part-5]
aliases: [AI Cost, LLM Cost, Token Cost, AI Observability, LLM Tracing, Latency]
---

# Cost, Latency and AI Observability

← [[79 AI Security]] · [[AI Engineering - Start Here|Home]] · **Next:** [[81 When Not to Use AI]] → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Work out what one AI call **costs** from its tokens, and why it takes **seconds**. You'll add **tracing**: one structured log line per model call, with the feature, tokens, time and cost. Then you'll turn the log into a report (cost per feature, p50 and p95 latency), find the expensive feature, fix it, and add a **cost gate** to CI.

> [!bug] Incident Card · Pagebound Season 3
> **Monday, 08:30.** The AI provider's invoice arrives. The team planned for **$150 a month**. The first week points to more than **three times** that.
>
> The boss asks: *"Which feature is it? Is it worth it? Can we fix it today?"* The invoice shows requests, tokens and a total. Nothing else.
>
> **Your job:** find where the money goes, and cut it without making answers worse.

## Lab 1 - Break It

*About 10 minutes. Offline.* We can't spend real money on a lab, so a **simulated model** plays the provider. It counts tokens, charges example prices, and takes time the way real models do: a start-up delay, then one output token after another.

> [!example]- sim_model.py (new: tokens, prices and time, offline)
> %% embed _tools/ai_labs/80/sim_model.py %%
> ```python
> """A simulated model with token counts, prices and latency, so cost labs run offline.
>
> PRICES are made-up round numbers in the usual shape: a big model costs far more than a
> small one, and output tokens cost more than input tokens. Check your provider's real page.
> """
> import random
>
> PRICES = {"big": (2.50, 10.00), "small": (0.10, 0.40)}   # dollars per 1 million tokens: in, out
> SPEED = {"big": (500, 20), "small": (200, 5)}           # ms to start, ms per output token
>
>
> def count_tokens(text):
>     return round(len(text.split()) * 1.3)               # about 1.3 tokens per English word
>
>
> def cost(model, in_tokens, out_tokens):
>     p_in, p_out = PRICES[model]
>     return (in_tokens * p_in + out_tokens * p_out) / 1_000_000
>
>
> class SimModel:
>     def __init__(self, seed=0):
>         self.rng = random.Random(seed)
>
>     def chat(self, messages, model="big", max_tokens=None, words=60, **_):
>         in_t = sum(count_tokens(m["content"]) for m in messages)
>         n = round(words * self.rng.uniform(0.6, 1.6))     # answers vary in length
>         if max_tokens:
>             n = min(n, int(max_tokens / 1.3))
>         text = " ".join(["word"] * n)
>         out_t = count_tokens(text)
>         start, per_token = SPEED[model]
>         ms = (start + in_t * 0.05 + out_t * per_token) * self.rng.lognormvariate(0, 0.3)
>         return {"text": text, "in_tokens": in_t, "out_tokens": out_t, "ms": round(ms),
>                 "model": model}
> ```

Pagebound now has three AI features: the **librarian chat** (76), the **review summary** on every book page (79), and the **agent** (78). Here they are as they shipped in v3.4:

> [!example]- app.py (new: the three features)
> %% embed _tools/ai_labs/80/app.py %%
> ```python
> """Pagebound's three AI features, as they shipped in v3.4. Each one calls chat()."""
> import random
>
> HANDBOOK = open("policies.md", encoding="utf-8").read().split("\n## ")[1:]
>
> V34 = {"models": {"librarian": "big", "summary": "big", "agent": "big"},
>        "history_turns": None,      # resend the whole chat every time
>        "cache_summaries": False,   # summarize the reviews on every page view
>        "max_tokens": None}         # no limit on answer length
>
>
> def top_sections(question, k=3):
>     words = set(question.lower().split())
>     return sorted(HANDBOOK, key=lambda s: -len(words & set(s.lower().split())))[:k]
>
>
> def librarian(question, history, chat, s):
>     if s["history_turns"] is not None:
>         history = history[-2 * s["history_turns"]:]        # keep only the last N turns
>     sources = "\n\n".join(top_sections(question))
>     messages = ([{"role": "system", "content": "Answer from these sources:\n" + sources}]
>                 + history + [{"role": "user", "content": question}])
>     return chat(messages, model=s["models"]["librarian"], max_tokens=s["max_tokens"],
>                 words=70, feature="librarian")
>
>
> def make_reviews(seed=1):
>     rng, out = random.Random(seed), {}
>     bits = ["I loved the characters", "the ending surprised me", "a slow start",
>             "beautifully written", "too long in the middle", "my book club argued for hours",
>             "I read it in one weekend", "the descriptions are wonderful"]
>     for book in range(1, 31):
>         out[book] = [f"{rng.choice(bits).capitalize()}, and {rng.choice(bits)}. "
>                      f"{rng.choice(bits).capitalize()}." for _ in range(rng.randint(20, 60))]
>     return out
>
>
> SUMMARY_CACHE = {}
>
>
> def summarize(book, reviews, chat, s):
>     key = (book, len(reviews))                 # a new review changes the key
>     if s["cache_summaries"] and key in SUMMARY_CACHE:
>         return SUMMARY_CACHE[key]
>     messages = [{"role": "system", "content": "Summarize what readers say in 2 sentences."},
>                 {"role": "user", "content": "\n".join(reviews)}]
>     reply = chat(messages, model=s["models"]["summary"], max_tokens=s["max_tokens"],
>                  words=40, feature="summary")
>     SUMMARY_CACHE[key] = reply
>     return reply
>
>
> def agent(question, chat, s, steps=3):
>     messages = [{"role": "system", "content": "You are Pagebound's librarian. Tools: "
>                  "search_catalog, check_availability, reserve. " * 6},
>                 {"role": "user", "content": question}]
>     for _ in range(steps):
>         reply = chat(messages, model=s["models"]["agent"], max_tokens=s["max_tokens"],
>                      words=25, feature="agent")
>         messages += [{"role": "assistant", "content": reply["text"]},
>                      {"role": "user", "content": "Tool result: " + "data " * 40}]
> ```

`day.py` replays one busy day: 400 chats, 6,000 book page views, 30 new reviews, 300 agent requests. It's seeded, so every run is the same.

> [!example]- day.py and bill.py (new)
> %% embed _tools/ai_labs/80/day.py %%
> ```python
> """One simulated day of Pagebound traffic (seeded, so every run is the same)."""
> import json, random
> import app
>
> QUESTIONS = [g["q"] for g in json.load(open("golden.json"))]
>
>
> def run_day(settings, chat, seed=7):
>     rng = random.Random(seed)
>     app.SUMMARY_CACHE.clear()
>     reviews = app.make_reviews()
>     events = (["chat"] * 400 + ["page_view"] * 6000 + ["new_review"] * 30
>               + ["agent"] * 300)
>     rng.shuffle(events)
>     for e in events:
>         if e == "chat":                                  # one chat = 1 to 8 questions
>             history = []
>             for _ in range(rng.randint(1, 8)):
>                 q = rng.choice(QUESTIONS)
>                 answer = app.librarian(q, history, chat, settings)["text"]
>                 history += [{"role": "user", "content": q},
>                             {"role": "assistant", "content": answer}]
>         elif e == "page_view":                           # popular books get most views
>             book = min(30, int(rng.paretovariate(1.2)))
>             app.summarize(book, reviews[book], chat, settings)
>         elif e == "new_review":
>             reviews[rng.randint(1, 30)].append("Just finished it, and I loved the characters.")
>         else:
>             app.agent("Is Dracula in?", chat, settings)
> ```
>
> %% embed _tools/ai_labs/80/bill.py %%
> ```python
> """Lab 1: run one day of v3.4 traffic. All we get is the provider's invoice."""
> from day import run_day
> from sim_model import SimModel, cost
> import app
>
> totals = {"calls": 0, "in": 0, "out": 0, "dollars": 0.0}
> model = SimModel()
>
>
> def chat(messages, **kw):
>     r = model.chat(messages, **kw)
>     totals["calls"] += 1
>     totals["in"] += r["in_tokens"]
>     totals["out"] += r["out_tokens"]
>     totals["dollars"] += cost(r["model"], r["in_tokens"], r["out_tokens"])
>     return r
>
>
> run_day(app.V34, chat)
> print("PROVIDER INVOICE (one day)")
> print(f"  requests:      {totals['calls']:>12,}")
> print(f"  input tokens:  {totals['in']:>12,}")
> print(f"  output tokens: {totals['out']:>12,}")
> print(f"  total:         ${totals['dollars']:>11,.2f}")
> print(f"  x 30 days:     ${totals['dollars'] * 30:>11,.2f}   (budget was $150 a month)")
> ```

```text
$ python bill.py
PROVIDER INVOICE (one day)
  requests:             8,740
  input tokens:     4,883,205
  output tokens:      559,940
  total:         $      17.81
  x 30 days:     $     534.22   (budget was $150 a month)
```

> [!bug] We know the total, and nothing else
> $534 a month against a $150 budget. But which feature? Which part of the prompt? Is it the long chats? The invoice can't say. Guessing ("let's use a smaller model everywhere!") might cut the wrong thing and make good answers worse.
>
> This is the same blindness as in [[59 Observability]]: you can't fix what you can't see.

## The Big Idea

### What a call costs

![[ai-cost-formula.svg]]

You pay for **tokens in** (everything you send: instructions, sources, chat history, the question) and **tokens out** (the answer). Output tokens usually cost several times more. A big model can cost **25 times** more than a small one. One call is a tiny fraction of a cent. The trouble is multiplying: calls × users × days.

### Why it takes seconds

![[ai-latency-parts.svg]]

A model writes its answer **one token at a time**. So **latency** (how long the user waits) mostly depends on how many tokens come *out*, and on the model's size. Shorter answers and smaller models are faster. **Streaming** (showing tokens as they arrive) doesn't make the answer faster, but the reader can start sooner.

Look at **p95**, not just the average. p95 means "95% of answers were faster than this". The slowest 5% are real people waiting.

### Trace every call

Observability for AI is the same idea as note 59: one **structured log line** per model call. Log the feature name, model, tokens in and out, milliseconds, cost, and a request id. Don't log the full prompt by default: it may hold personal data (note 79).

Then cost and latency become questions you can answer with a query.

## Lab 2 - Fix It

*About 20 minutes.*

### Step 1: trace every call

A small wrapper around `chat()` writes one JSON line per call. The app code doesn't change; each feature already passes its name.

> [!example]- tracing.py and trace_day.py (new)
> %% embed _tools/ai_labs/80/tracing.py %%
> ```python
> """Lab 2, step 1: wrap every model call and write one structured log line (note 59)."""
> import json, uuid
> from sim_model import cost
>
>
> def traced(chat, log_file):
>     def wrapper(messages, feature="unknown", **kw):
>         r = chat(messages, **kw)
>         log_file.write(json.dumps({
>             "request_id": uuid.uuid4().hex[:8], "feature": feature, "model": r["model"],
>             "in_tokens": r["in_tokens"], "out_tokens": r["out_tokens"], "ms": r["ms"],
>             "cost": round(cost(r["model"], r["in_tokens"], r["out_tokens"]), 6)}) + "\n")
>         return r
>     return wrapper
> ```
>
> %% embed _tools/ai_labs/80/trace_day.py %%
> ```python
> """Lab 2: replay the same day with tracing on. Usage: python trace_day.py [--fixed]"""
> import sys
> import app
> from day import run_day
> from sim_model import SimModel
> from tracing import traced
>
> V35 = {"models": {"librarian": "big", "summary": "small", "agent": "big"},
>        "history_turns": 3,         # fix 2: keep the last 3 turns, not the whole chat
>        "cache_summaries": True,    # fix 1: summarize again only when a review arrives
>        "max_tokens": 200}          # fix 3: cap answer length
>
> if __name__ == "__main__":
>     settings = V35 if "--fixed" in sys.argv else app.V34
>     with open("calls.jsonl", "w") as log:
>         run_day(settings, traced(SimModel().chat, log))
>     print("wrote calls.jsonl with", "v3.5" if settings is V35 else "v3.4", "settings")
> ```

```text
$ python trace_day.py
wrote calls.jsonl with v3.4 settings
$ head -2 calls.jsonl
{"request_id": "aab260ab", "feature": "summary", "model": "big", "in_tokens": 508, "out_tokens": 75, "ms": 2547, "cost": 0.00202}
{"request_id": "7b9fa9d4", "feature": "summary", "model": "big", "in_tokens": 828, "out_tokens": 44, "ms": 1435, "cost": 0.00251}
```

(Your request ids will differ: they're random.)

### Step 2: turn the log into answers

> [!example]- report.py (new)
> %% embed _tools/ai_labs/80/report.py %%
> ```python
> """Lab 2, step 2: turn the log into answers. Which feature costs what? How slow?"""
> import json
> from collections import defaultdict
>
>
> def pct(values, p):
>     values = sorted(values)
>     return values[min(len(values) - 1, int(len(values) * p / 100))]
>
>
> rows = [json.loads(line) for line in open("calls.jsonl")]
> by = defaultdict(list)
> for r in rows:
>     by[r["feature"]].append(r)
> total = sum(r["cost"] for r in rows)
>
> print(f"{'feature':<10}{'calls':>7}{'tokens in':>12}{'$ / day':>9}{'share':>7}"
>       f"{'p50 ms':>8}{'p95 ms':>8}")
> for feature, rs in sorted(by.items(), key=lambda kv: -sum(r["cost"] for r in kv[1])):
>     dollars = sum(r["cost"] for r in rs)
>     ms = [r["ms"] for r in rs]
>     print(f"{feature:<10}{len(rs):>7,}{sum(r['in_tokens'] for r in rs):>12,}{dollars:>9.2f}"
>           f"{dollars / total:>7.0%}{pct(ms, 50):>8,}{pct(ms, 95):>8,}")
> print(f"{'TOTAL':<10}{len(rows):>7,}{sum(r['in_tokens'] for r in rows):>12,}{total:>9.2f}"
>       f"   -> ${total * 30:,.0f} a month")
> ```

```text
$ python report.py
feature     calls   tokens in  $ / day  share  p50 ms  p95 ms
summary     6,000   3,903,307    13.19    74%   1,653   2,938
librarian   1,840     839,133     3.95    22%   2,479   4,543
agent         900     140,765     0.67     4%   1,191   2,058
TOTAL       8,740   4,883,205    17.81   -> $534 a month
```

Now it's obvious. **74%** of the money is the review summary, a feature nobody worried about. It re-summarizes all of a book's reviews on **every page view**, 6,000 times a day, although only 30 new reviews arrived.

### Step 3: fix the biggest cost first

`trace_day.py` already holds the fixes, as the `V35` settings:

1. **Cache the summary** until a new review arrives (the key includes the review count). This is [[57 Caching]] again.
2. **Keep the last 3 turns** of a chat, not the whole history (see note 72).
3. **Cap answer length** with `max_tokens`. It changed nothing today; it protects you from one runaway answer.
4. **Small model for summaries.** Summaries are an easy task. Only do this after your evals agree (note 77), never on a hunch.

```text
$ python trace_day.py --fixed
wrote calls.jsonl with v3.5 settings
$ python report.py
feature     calls   tokens in  $ / day  share  p50 ms  p95 ms
librarian   1,840     720,623     3.65    84%   2,476   4,590
agent         900     141,175     0.67    16%   1,212   2,116
summary        55      40,014     0.01     0%     497     971
TOTAL       2,795     901,812     4.33   -> $130 a month
```

![[ai-cost-by-feature.svg]]

From $534 to **$130 a month**, and the summary got faster too. Trimming chat history only saved a little. That's normal: measure each fix, keep what helps. The librarian is now 84% of the bill, so it's the next thing to look at.

### Step 4: a cost gate in CI

Like the quality gate in [[77 Evals]], a test fails the build if a change makes a day too expensive or too slow:

> [!example]- test_budget.py (new)
> %% embed _tools/ai_labs/80/test_budget.py %%
> ```python
> """A cost and speed gate for CI, like the quality gate in note 77."""
> import io, json
> import app
> from day import run_day
> from sim_model import SimModel
> from trace_day import V35
> from tracing import traced
>
>
> def simulate(settings):
>     log = io.StringIO()
>     run_day(settings, traced(SimModel().chat, log))
>     return [json.loads(line) for line in log.getvalue().splitlines()]
>
>
> def test_month_stays_under_budget():
>     assert sum(r["cost"] for r in simulate(V35)) * 30 < 150
>
>
> def test_librarian_p95_under_5_seconds():
>     ms = sorted(r["ms"] for r in simulate(V35) if r["feature"] == "librarian")
>     assert ms[int(len(ms) * 0.95)] < 5000
>
>
> def test_summary_is_cached_until_a_new_review():
>     calls = []
>     fake = lambda messages, **kw: calls.append(1) or {"text": "ok"}
>     reviews = ["Great.", "Slow."]
>     app.SUMMARY_CACHE.clear()
>     app.summarize(6, reviews, fake, V35)
>     app.summarize(6, reviews, fake, V35)
>     reviews.append("Loved it.")
>     app.summarize(6, reviews, fake, V35)
>     assert len(calls) == 2
> ```

```text
$ python -m pytest -v test_budget.py
test_budget.py::test_month_stays_under_budget PASSED                     [ 33%]
test_budget.py::test_librarian_p95_under_5_seconds PASSED                [ 66%]
test_budget.py::test_summary_is_cached_until_a_new_review PASSED         [100%]
============================== 3 passed in 0.42s ==============================
```

> [!warning] Simulated, not measured
> These numbers come from a simulated model with **example prices**, so you can run the lab for free. With your key, `llm.chat` already returns real `in_tokens`, `out_tokens` and `ms`: pass it to `traced()` and multiply by your provider's real price list. In production, also set a **spending limit** in the provider's dashboard and alert when it's near.

### Ship it

```bash
git add .
git commit -m "Trace every model call; cache summaries; trim chat history; cost gate in CI"
```

```markdown
## 80 - The AI bill was 3.5x the budget, and the invoice couldn't say why
- **What broke:** no per-call data; review summaries re-ran on every page view.
- **Fix:** one JSON log line per call (feature, model, tokens, ms, cost); report by feature;
  cached summaries, last 3 chat turns, max_tokens, small model for summaries.
- **Result:** $534 -> $130 a month (simulated day). CI gate: under $150, p95 under 5 s.
```

## Practice

**1.** A call sends 2,000 tokens and gets 100 back, on the big model ($2.50 in, $10 out per million). What does it cost? What about 10,000 calls a day for 30 days?

> [!example]- Answer to question 1
> 2,000 × 2.50 / 1,000,000 + 100 × 10 / 1,000,000 = 0.005 + 0.001 = **$0.006**. × 10,000 × 30 = **$1,800 a month**. Small numbers multiply fast.

**2.** Which makes an answer *faster*: sending half as many input tokens, or asking for half as many output tokens?

> [!example]- Answer to question 2
> Fewer **output** tokens. Output is written one token at a time; input is read all at once. (Fewer input tokens still saves money.)

**3.** Why does the trace log the feature name and tokens, but not the prompt text?

> [!example]- Answer to question 3
> Feature and tokens answer the cost and speed questions. The prompt may contain personal data (note 79), and it makes logs huge. If you need prompts for debugging, log a small, redacted sample, and delete it on a schedule.

**4.** A teammate wants to switch the **librarian** to the small model to save money. What do you ask for before you agree?

> [!example]- Answer to question 4
> An eval run (note 77) for both models on the golden set. If the small model scores as well, switch. If it drops, the saving isn't worth the wrong answers. Cost, speed and quality are decided together, with numbers.

**5. Roadmap exercise.** Add an `outcome` field to each trace line (`"ok"`, `"fallback"` or `"blocked"`, from notes 74 and 79). What new question can the report answer?

> [!example]- Answer to question 5
> "What share of answers are fallbacks or blocked, per feature?" A rising fallback rate means the provider is struggling (note 74). A burst of blocked answers may mean an attack (note 79). Both deserve an alert.

## Can You Do This?

- [ ] Work out the cost of a call from tokens and prices
- [ ] Explain why output tokens drive latency
- [ ] Log one structured line per model call
- [ ] Report cost and p50/p95 latency per feature
- [ ] Cut cost with caching, shorter prompts and the right model
- [ ] Add a cost and latency gate to CI

## Summary

> [!success] Remember
> - **Cost** = tokens in × price in + tokens out × price out, multiplied by traffic.
> - **Latency** grows with output tokens and model size. Watch **p95**.
> - **Trace every call**: feature, model, tokens, ms, cost, request id. Not the raw prompt.
> - Fix the **biggest** cost first, measure each fix, and check quality with evals.
> - Put a **budget** in CI and a spending limit at the provider.

**Next:** [[81 When Not to Use AI]]: the cheapest model call is the one you don't make.
