---
title: LLM Calls in Production
tags: [ai-engineering, llm, reliability, part-2]
aliases: [LLM Calls in Production, Rate Limits, Retries and Backoff, LLM Timeout, LLM Caching, Fallback]
---

# LLM Calls in Production

← [[73 Prompts and Structured Output]] · [[AI Engineering - Start Here|Home]] · **Next:** [[75 Vector Search]] → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Wrap every AI call in four layers: a **cache**, a **timeout**, **retries with backoff** for the right errors only, and a polite **fallback**. You'll measure the difference on 200 simulated questions: no more error pages, fewer API calls, and much shorter waits.

> [!bug] Incident Card · Pagebound Season 3
> **Sunday, 20:00.** Ask the Librarian goes live. By 20:30, three things happen:
>
> - Some members see a raw error page: `LLMError: HTTP 429: rate limit`.
> - A few wait **30 seconds** for an answer, then give up.
> - The usage page shows **"What are your opening hours?"** answered 40 times, each one paid for.
>
> **Your job:** make the librarian calm under a bad evening, using things you already learned in Phase 4.

## Lab 1 - Break It

*About 10 minutes.* No key needed: we simulate a bad evening with the fake model from [[73 Prompts and Structured Output]]. It fails **15%** of calls with `429` (too many requests) or `503` (overloaded), and hangs for **30 s** on another 5%. Time is simulated, so the script finishes in a second.

The questions are like real traffic: 40% are the same four common questions, and the rest are unique.

> [!example]- load_test.py (new, runs both Lab 1 and Lab 2)
> %% embed _tools/ai_labs/74/load_test.py %%
> ```python
> """Lab 1 and Lab 2: 200 member questions on a bad evening, naive vs resilient.
> The fake LLM fails 15% of the time (429/503) and hangs for 30 s another 5%.
> Time is simulated, so this runs in a second."""
> import random
> from fake_llm import FakeLLM
> from llm import LLMError
> from resilient import FALLBACK, ResilientLLM
>
> COMMON = ["Do you have Dracula?", "What are your opening hours?",
>           "Can I renew a book online?", "Any books like Treasure Island?"]
> rng = random.Random(1)
> questions = [rng.choice(COMMON) if rng.random() < 0.4 else f"Unique question {i}"
>              for i in range(200)]
>
> def report(name, fake, answered, fell_back, crashed, extra=""):
>     print(f"{name}: answered {answered}, fallback {fell_back}, errors shown {crashed}, "
>           f"API calls {fake.calls}, total wait {fake.clock:.0f} s, "
>           f"slowest wait per question {extra}")
>
> # --- Lab 1: the naive way: one call, default 60 s timeout, no retry, no cache.
> fake = FakeLLM(reply_fn=lambda m: "An answer.", fail_rate=0.15, slow_rate=0.05, seed=3)
> answered = crashed = 0
> worst = 0.0
> for q in questions:
>     before = fake.clock
>     try:
>         fake.chat([{"role": "user", "content": q}], temperature=0, timeout=60)
>         answered += 1
>     except LLMError:
>         crashed += 1
>     worst = max(worst, fake.clock - before)
> report("Naive    ", fake, answered, 0, crashed, f"{worst:.0f} s")
>
> # --- Lab 2: the resilient way.
> fake = FakeLLM(reply_fn=lambda m: "An answer.", fail_rate=0.15, slow_rate=0.05, seed=3)
> safe = ResilientLLM(fake.chat, timeout=10, tries=3, seed=3,
>                     sleep=lambda s: setattr(fake, "clock", fake.clock + s))
> answered = fell_back = 0
> worst = 0.0
> for q in questions:
>     before = fake.clock
>     text = safe.ask([{"role": "user", "content": q}], temperature=0)
>     fell_back += text == FALLBACK
>     answered += text != FALLBACK
>     worst = max(worst, fake.clock - before)
> report("Resilient", fake, answered, fell_back, 0, f"{worst:.0f} s")
> print(f"Cache hits: {safe.hits} of {len(questions)} questions")
> ```

The first half is the naive way: one call per question, a 60-second timeout, no retry and no cache.

```text
$ python load_test.py
Naive    : answered 170, fallback 0, errors shown 30, API calls 200, total wait 434 s, slowest wait per question 30 s
```

> [!bug] Three problems, measured
> **30 members saw an error page.** Some waited **30 s**. And we paid for **200 calls**, though many questions were the same.

## The Big Idea

You've seen every one of these problems before, just not with AI. An AI API is a **remote service** that is slow, rate-limited and sometimes down. So the Phase 4 tools apply, one layer each:

![[ai-resilient-call.svg]]

**1. Cache** (from [[57 Caching]]). If the same messages were asked at temperature 0, reuse the answer. The cache key is a **hash** of the whole message list and the temperature, so a different question or setting never gets the wrong answer. Don't cache temperature 1: there, a different answer each time is the point.

**2. Timeout.** A 60-second default is far too long for a person. Pick the longest wait a member will accept (here, 10 s), and stop there.

**3. Retry with backoff and jitter** (from [[63 Distributed Computing]]). Retry only errors that can get better by waiting:

| Error | Meaning | Retry? |
|---|---|---|
| `429` | Too many requests: you hit the **rate limit** | Yes, after a pause |
| `500`, `502`, `503`, timeout | The service had a bad moment | Yes, a few times |
| `400`, `401`, `403` | Your request or key is wrong | **No**: it will fail again |

Wait longer each time (1 s, 2 s, 4 s: **exponential backoff**), plus a random extra bit (**jitter**), so that a thousand clients don't all retry at the same moment:

![[p4-backoff.svg]]

**4. Fallback.** When everything fails, show a calm message, not a stack trace. The page still works; the AI part is **gracefully degraded**.

> [!tip] And for slow jobs: a queue
> Some AI work doesn't need an instant answer: summarizing 500 new reviews, or tagging the whole catalog. Don't do it in a web request. Put it on a queue and let a worker do it with retries, exactly as in [[58 Message Queues]].

## Lab 2 - Fix It

*About 20 minutes.* Here are the four layers in one small class. The model call and the `sleep` function are passed in, so tests can use fakes again.

> [!example]- resilient.py (new)
> %% embed _tools/ai_labs/74/resilient.py %%
> ```python
> """Lab 2: a safe way to call an LLM. Timeout + retry with backoff + cache + fallback."""
> import hashlib, json, random, time
> from llm import LLMError
>
> RETRYABLE = ("429", "500", "502", "503", "timed out", "timeout")
> FALLBACK = "Sorry, the librarian is busy right now. Please try again in a minute."
>
>
> class ResilientLLM:
>     def __init__(self, chat, timeout=10, tries=3, base_delay=1.0, sleep=time.sleep,
>                  seed=None):
>         self.chat, self.timeout, self.tries = chat, timeout, tries
>         self.base_delay, self.sleep = base_delay, sleep
>         self.rng = random.Random(seed)
>         self.cache, self.hits = {}, 0
>
>     def _key(self, messages, temperature):
>         raw = json.dumps([messages, temperature], sort_keys=True)
>         return hashlib.sha256(raw.encode()).hexdigest()
>
>     def ask(self, messages, temperature=0):
>         # 1. Cache: only steady answers (temperature 0) are safe to reuse. See note 57.
>         key = self._key(messages, temperature)
>         if temperature == 0 and key in self.cache:
>             self.hits += 1
>             return self.cache[key]
>         for attempt in range(1, self.tries + 1):
>             try:
>                 # 2. Timeout: never wait 60 s for an answer nobody will read.
>                 reply = self.chat(messages, temperature=temperature, timeout=self.timeout)
>                 if temperature == 0:
>                     self.cache[key] = reply["text"]
>                 return reply["text"]
>             except LLMError as e:
>                 if not any(code in str(e) for code in RETRYABLE) or attempt == self.tries:
>                     break                                   # 4. give up politely
>                 # 3. Backoff with jitter: wait 1 s, 2 s, 4 s... plus a random bit (note 63).
>                 self.sleep(self.base_delay * 2 ** (attempt - 1) * (1 + self.rng.random()))
>         return FALLBACK
> ```

Now run the whole script again. The second half uses `ResilientLLM` on the same 200 questions, with the same failures:

```text
$ python load_test.py
Naive    : answered 170, fallback 0, errors shown 30, API calls 200, total wait 434 s, slowest wait per question 30 s
Resilient: answered 200, fallback 0, errors shown 0, API calls 146, total wait 206 s, slowest wait per question 16 s
Cache hits: 81 of 200 questions
```

![[ai-naive-vs-resilient.svg]]

> [!success] Every number improved
> - **200 of 200 answered**, no error pages. Retries hid every failure.
> - **146 API calls instead of 200.** The cache answered 81 questions. The retries added some calls back, but we still pay for 54 fewer.
> - **Worst wait 16 s instead of 30 s**, and the total wait more than halved, because the 10-second timeout cuts hangs short and a retry is usually fast.

`fallback 0` here only means this simulated evening never failed three times in a row for one question. With a real outage it would, and members would see the polite message.

Test the rules too: retry a 429, don't retry a 400, double the wait, cache only temperature 0.

> [!example]- test_resilient.py (new)
> %% embed _tools/ai_labs/74/test_resilient.py %%
> ```python
> """Offline tests for ResilientLLM. Usage: python -m pytest -q test_resilient.py"""
> from llm import LLMError
> from resilient import FALLBACK, ResilientLLM
>
> MSG = [{"role": "user", "content": "hi"}]
>
>
> class Script:
>     """Raises or returns, one step per call."""
>     def __init__(self, *steps):
>         self.steps, self.calls = list(steps), 0
>
>     def chat(self, messages, temperature=0, timeout=60):
>         step = self.steps[min(self.calls, len(self.steps) - 1)]
>         self.calls += 1
>         if isinstance(step, Exception):
>             raise step
>         return {"text": step}
>
>
> def make(script):
>     waits = []
>     return ResilientLLM(script.chat, tries=3, seed=0, sleep=waits.append), waits
>
>
> def test_retries_a_429_then_succeeds():
>     llm, waits = make(Script(LLMError("HTTP 429: slow down"), "hello"))
>     assert llm.ask(MSG) == "hello"
>     assert len(waits) == 1 and 1 <= waits[0] < 2
>
>
> def test_does_not_retry_a_bad_request():
>     script = Script(LLMError("HTTP 400: bad key"))
>     llm, waits = make(script)
>     assert llm.ask(MSG) == FALLBACK
>     assert script.calls == 1 and waits == []
>
>
> def test_backoff_doubles_then_gives_up():
>     script = Script(LLMError("HTTP 503: overloaded"))
>     llm, waits = make(script)
>     assert llm.ask(MSG) == FALLBACK
>     assert script.calls == 3
>     assert 1 <= waits[0] < 2 and 2 <= waits[1] < 4
>
>
> def test_cache_only_for_temperature_zero():
>     script = Script("a", "b", "c")
>     llm, _ = make(script)
>     assert llm.ask(MSG, temperature=0) == llm.ask(MSG, temperature=0) == "a"
>     assert llm.ask(MSG, temperature=1) == "b"
>     assert llm.ask(MSG, temperature=1) == "c"
> ```

```text
$ python -m pytest -v test_resilient.py
test_resilient.py::test_retries_a_429_then_succeeds PASSED               [ 25%]
test_resilient.py::test_does_not_retry_a_bad_request PASSED              [ 50%]
test_resilient.py::test_backoff_doubles_then_gives_up PASSED             [ 75%]
test_resilient.py::test_cache_only_for_temperature_zero PASSED           [100%]
============================== 4 passed in 0.10s ==============================
```

> [!info]- Use it with the real model
> ```python
> import llm
> from resilient import ResilientLLM
>
> librarian = ResilientLLM(llm.chat, timeout=10)
> print(librarian.ask([{"role": "user", "content": "Do you have Dracula?"}]))
> ```
> The real `llm.chat` raises `LLMError("HTTP 429: ...")` and `LLMError("network problem or timeout: ...")`, so the same retry rules work. On a free tier you'll see real 429s if you send many requests in a minute.

```bash
git add .
git commit -m "Resilient LLM calls: cache, 10 s timeout, backoff with jitter, fallback"
git tag v3.2
```

```markdown
## 74 - Error pages and 30-second waits on launch night
- **What broke:** 30 of 200 questions showed errors; some waited 30 s; repeated questions were paid for again.
- **Why:** One raw API call, a 60 s timeout, no retry, no cache.
- **Fix:** ResilientLLM: cache (temperature 0), 10 s timeout, retry 429/5xx with backoff + jitter, fallback text.
- **Result:** 200/200 answered, 146 calls instead of 200, worst wait 16 s (simulated).
```

> [!success] Boss check: release v3.2
> Part 2 is done. Pagebound can **talk** to an LLM (72), get **structured data** it can trust (73), and survive a **bad evening** (74). Tag `v3.2`.

## Practice

**1. Retry or not?** For each error, say retry or not, and why: (a) `HTTP 401: invalid key`, (b) `HTTP 429`, (c) a timeout after 10 s, (d) `HTTP 400: context length exceeded`.

> [!example]- Answer to question 1
> (a) **No**: the key is wrong; fix the config. (b) **Yes**, with backoff. (c) **Yes**, a few times. (d) **No**: the request is too big and will fail again; trim the history or the data (note 72).

**2. The cache key.** Why does the cache key include the whole message list and the temperature, not just the last question?

> [!example]- Answer to question 2
> The same last question can need a different answer in a different conversation ("What about the second one?"), or with a different system prompt. Hashing everything that goes in guarantees we only reuse an answer for exactly the same request.

**3. Stale answers.** The librarian's answer to "Do you have Dracula?" is cached. A member borrows the last copy. What goes wrong, and how do you fix it?

> [!example]- Answer to question 3
> The cache keeps saying "yes, available", which is now wrong: the same staleness problem as in [[57 Caching]]. Fix: give the cache a TTL, and better, never let the model state live facts from memory. Fetch availability from the database for each answer (note 78 lets the model call a tool for this).

**4. Why jitter?** The free tier allows 15 requests per minute. 100 members hit a 429 at the same second. What happens with plain backoff, and what does jitter change?

> [!example]- Answer to question 4
> With plain backoff, all 100 retry exactly 1 s later, hit the limit together again, then all retry at 2 s, and so on. Jitter spreads them out over time, so more of them get through on each try.

**5. Roadmap exercise.** In `load_test.py`, change `fail_rate=0.15` to `0.5` for both runs. What happens to "fallback" for the resilient version, and what does that tell you?

> [!example]- Answer to question 5
> The real run gives:
> ```text
> Naive    : answered 99, fallback 0, errors shown 101, API calls 200, total wait 421 s, slowest wait per question 30 s
> Resilient: answered 184, fallback 16, errors shown 0, API calls 229, total wait 450 s, slowest wait per question 26 s
> ```
> **16 members get the fallback**, the resilient version now makes **more** calls than the naive one (229 vs 200), and the total wait is longer, all from retries and backoff. Retries help with **bad moments**, not with a **broken service**. For a real outage you'd add a **circuit breaker**: after many failures, stop calling for a while and show the fallback right away.

## Can You Do This?

- [ ] Explain why an AI API needs the same care as any remote service
- [ ] Cache only what is safe to reuse, with a key that covers the whole request
- [ ] Choose a timeout from what a user will accept
- [ ] Retry only retryable errors, with backoff and jitter
- [ ] Show a fallback instead of an error page
- [ ] Move slow, non-urgent AI work to a queue

## Summary

> [!success] Remember
> - An AI API is a **slow, limited, sometimes-down** remote service. Use the Phase 4 tools.
> - **Cache** temperature-0 answers. Key = hash of everything you send.
> - **Timeout** short. **Retry** only 429, 5xx and timeouts, with **backoff + jitter**.
> - **Fallback** to a calm message. Never show a stack trace.
> - Not urgent? Put it on a **queue**.

**Next:** [[75 Vector Search]]: find books by meaning, with AI embeddings.
