---
title: When Not to Use AI
tags: [ai-engineering, design, fine-tuning, part-5]
aliases: [When Not to Use AI, Rules vs ML vs LLM, Fine-Tuning, Choosing AI]
---

# When Not to Use AI

← [[80 Cost, Latency and AI Observability]] · [[AI Engineering - Start Here|Home]] · **Next:** [[82 AI Final Project]] → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Choose the simplest tool that works: **plain rules**, **machine learning**, or an **LLM**. You'll see a model "learn" a rule you could have written in four lines, and break the day the rule changes. Then you'll split a feature so AI does the fuzzy part and code does the exact part. You'll also know when **fine-tuning** makes sense, and when RAG or a better prompt is the right answer.

> [!bug] Incident Card · Pagebound Season 3
> **Thursday, 11:00.** Two pull requests arrive on the same day.
>
> One trains a model on last year's fee records to "predict" each member's late fee. The other sends the whole handbook to the LLM and asks it to work out the fee. Both authors say: *"It's AI, so it's smarter."*
>
> The handbook says: 20 cents a day, at most 5 dollars, and children's items are free.
>
> **Your job:** decide, with evidence, what should compute a late fee.

## Lab 1 - Break It

*About 15 minutes.*

### Part 1: a model that learns the fee (offline)

The first pull request trains three models on 2,000 past fee records. Then it tests them on 500 new ones, as in [[69 How Machines Learn]]. Then the library raises the fee to 25 cents a day.

> [!example]- fee_ml.py (new)
> %% embed _tools/ai_labs/81/fee_ml.py %%
> ```python
> """Lab 1: a teammate trained a model to predict late fees from 2,000 past records."""
> import random
> from sklearn.linear_model import LinearRegression
> from sklearn.tree import DecisionTreeRegressor
> from fees import late_fee
>
> rng = random.Random(42)
>
>
> def records(n, fee=late_fee):
>     rows = [(min(90, int(rng.expovariate(1 / 12))), rng.random() < 0.2) for _ in range(n)]
>     return [[d, int(c)] for d, c in rows], [fee(d, c) for d, c in rows]
>
>
> X, y = records(2000)
> X_test, y_test = records(500)
> for name, model in [("linear regression", LinearRegression()),
>                     ("decision tree, depth 3", DecisionTreeRegressor(max_depth=3)),
>                     ("decision tree, no limit", DecisionTreeRegressor(random_state=0))]:
>     model.fit(X, y)
>     errors = [abs(round(p) - t) for p, t in zip(model.predict(X_test), y_test)]
>     exact = sum(e == 0 for e in errors) / len(errors)
>     print(f"{name:<25} exact to the cent: {exact:5.1%}   worst error: {max(errors)/100:5.2f} dollars")
>
> print("\nNext month the fee goes up to 25 cents a day. The rule is one line to change.")
> new_rule = lambda d, c: 0 if c or d <= 0 else min(d * 25, 500)
> X_new, y_new = records(500, fee=new_rule)
> exact = sum(round(p) == t for p, t in zip(model.predict(X_new), y_new)) / len(y_new)
> print(f"Best model on the new rule: exact to the cent: {exact:.1%}"
>       " (it needs months of new records to catch up)")
> ```

```text
$ python fee_ml.py
linear regression         exact to the cent:  0.0%   worst error:  2.60 dollars
decision tree, depth 3    exact to the cent: 10.2%   worst error:  0.74 dollars
decision tree, no limit   exact to the cent: 100.0%   worst error:  0.00 dollars

Next month the fee goes up to 25 cents a day. The rule is one line to change.
Best model on the new rule: exact to the cent: 36.2% (it needs months of new records to catch up)
```

Look closely at the "perfect" tree. There are only about 180 possible inputs (0 to 90 days, child or not), so it simply **memorized the fee table**. It is a slower, harder-to-read copy of a rule we already had. And when the rule changed, it was wrong for most members, with no data to learn the new rule from.

### Part 2: ask the LLM (needs your key)

The second pull request asks the LLM to work out 20 fees from the handbook:

> [!example]- fee_llm.py (new)
> %% embed _tools/ai_labs/81/fee_llm.py %%
> ```python
> """Lab 1, part 2 (needs your API key): ask the LLM to work out the fee itself."""
> import random
> import llm
> from fees import late_fee
>
> POLICY = open("policies.md", encoding="utf-8").read()
> rng = random.Random(1)
> right, spent_ms, tokens = 0, 0, 0
> cases = [(rng.choice([3, 9, 18, 24, 26, 31, 47, 88]), rng.random() < 0.25) for _ in range(20)]
> for days, child in cases:
>     who = "a children's book" if child else "a novel"
>     r = llm.chat([{"role": "system", "content": POLICY},
>                   {"role": "user", "content": f"I returned {who} {days} days late. "
>                    "How much do I owe? Reply with only the amount in dollars, like 1.40"}],
>                  temperature=0)
>     spent_ms, tokens = spent_ms + r["ms"], tokens + r["in_tokens"] + r["out_tokens"]
>     try:
>         ok = round(float(r["text"].strip().lstrip("$")) * 100) == late_fee(days, child)
>     except ValueError:
>         ok = False
>     right += ok
>     print(f"{days:>3} days, {who:<17} model: {r['text'].strip():<8} rule: "
>           f"{late_fee(days, child) / 100:.2f}  {'ok' if ok else 'WRONG'}")
> print(f"\n{right}/20 right, {spent_ms / 20:.0f} ms and {tokens // 20} tokens per answer")
> ```

```text
$ python fee_llm.py
<!-- OUTPUT: fee_llm -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

Even if it gets all 20 right, look at the last line: hundreds of milliseconds and hundreds of tokens per answer, for something plain code does in a fraction of a microsecond. And "20 right" isn't proof. You can test a rule, but you can only **score** a model. A model that is right 99% of the time is still wrong for 1 member in 100.

> [!bug] What went wrong
> Both pull requests used AI for a problem that has an **exact, written answer**. They got something slower, costlier and harder to test, which goes stale the moment the rule changes.

## The Big Idea

### Pick the simplest tool that works

![[ai-decision-ladder.svg]]

| | Rules (plain code) | Machine learning | LLM |
|---|---|---|---|
| Use when | you can write the rule down | you have labeled examples of a pattern you can't write | the input is messy language, or the output is open text |
| Pagebound example | late fee, opening hours | late-return risk (69-70) | questions, summaries (72-79) |
| Right answers | always, and testable | most of the time (a score) | most of the time (a score) |
| Cost and speed | free, microseconds | cheap, milliseconds | per token, seconds |
| When the rules change | edit one line | needs new data | edit the prompt or sources |

Rules are not "less advanced". In note 69, the hand-written rule scored **71.4%** and the model **80%**, because nobody could write down what makes a return late. Here it's the opposite. Use whatever wins, with numbers.

### Often the answer is both

A member writes *"I brought Emma back about a week and two days late."* No rule can read that sentence. But once you know `days_late = 9`, no model should do the sums. So split it:

- **LLM:** turn messy language into structured data ([[73 Prompts and Structured Output]]).
- **Code:** validate it and compute the exact answer.

### Prompt, RAG or fine-tuning?

![[ai-prompt-rag-finetune.svg]]

**Fine-tuning** means training an existing model a little more on your own examples, which changes its weights. It's good at teaching a **style or a narrow task** (always answer in our tone, classify our 12 ticket types), and it can let a small model do a big model's job at scale. It's bad at teaching **facts**: the facts get baked in and go stale, and the model still can't cite them.

So try a **better prompt** first, then **RAG** for your own changing facts, and only then fine-tuning. Each step needs an eval ([[77 Evals]]) to prove it helped.

## Lab 2 - Fix It

*About 15 minutes. Offline.*

### Step 1: the rule, as a rule

> [!example]- fees.py (new)
> %% embed _tools/ai_labs/81/fees.py %%
> ```python
> """Lab 2: the late fee is a rule from the handbook, so write it as a rule."""
> FEE_PER_DAY = 20      # cents
> MAX_FEE = 500         # cents (5 dollars)
>
>
> def late_fee(days_late, childrens_item=False):
>     """Fee in cents for one item. Handbook, 'Late fees' section."""
>     if childrens_item or days_late <= 0:
>         return 0
>     return min(days_late * FEE_PER_DAY, MAX_FEE)
> ```

Every sentence of the handbook becomes a test. When the fee goes up, you change `FEE_PER_DAY` and one test.

> [!example]- test_fees.py (new)
> %% embed _tools/ai_labs/81/test_fees.py %%
> ```python
> """Every line of the handbook rule, as a test. A rule can be checked; a model can only be scored."""
> from fees import late_fee
>
>
> def test_on_time_is_free():
>     assert late_fee(0) == 0
>
>
> def test_twenty_cents_a_day():
>     assert late_fee(1) == 20 and late_fee(9) == 180
>
>
> def test_never_more_than_five_dollars():
>     assert late_fee(25) == 500 and late_fee(400) == 500
>
>
> def test_childrens_items_are_free():
>     assert late_fee(30, childrens_item=True) == 0
> ```

```text
$ python -m pytest -q test_fees.py
....                                                                     [100%]
4 passed in 0.01s
```

### Step 2: AI for the fuzzy part, code for the exact part

> [!example]- fee_answer.py (new)
> %% embed _tools/ai_labs/81/fee_answer.py %%
> ```python
> """Lab 2: AI for the fuzzy part (understanding the member), a rule for the exact part."""
> import json, timeit
> from fake_llm import FakeLLM
> from fees import late_fee
>
> EXTRACT = ('From the member\'s message, reply with JSON only: '
>            '{"days_late": int, "childrens_item": bool}')
>
>
> def answer(message, chat):
>     reply = chat([{"role": "system", "content": EXTRACT},
>                   {"role": "user", "content": message}], temperature=0, json_mode=True)
>     facts = json.loads(reply["text"])                         # validate it, as in note 73
>     days, child = int(facts["days_late"]), bool(facts["childrens_item"])
>     return f"Your late fee is {late_fee(days, child) / 100:.2f} dollars."
>
>
> fake = FakeLLM(replies=['{"days_late": 9, "childrens_item": false}',
>                         '{"days_late": 40, "childrens_item": false}',
>                         '{"days_late": 12, "childrens_item": true}'])
> for msg in ["I brought Emma back about a week and two days late, what do I owe?",
>             "Treasure Island was over a month late. Like 40 days.",
>             "My son's dinosaur book is 12 days late, sorry!"]:
>     print(f"{msg}\n  -> {answer(msg, fake.chat)}")
>
> n = 100_000
> seconds = timeit.timeit(lambda: late_fee(9), number=n)
> print(f"\nlate_fee() alone: {seconds / n * 1e6:.2f} microseconds a call, free, exact, testable")
> ```

```text
$ python fee_answer.py
I brought Emma back about a week and two days late, what do I owe?
  -> Your late fee is 1.80 dollars.
Treasure Island was over a month late. Like 40 days.
  -> Your late fee is 5.00 dollars.
My son's dinosaur book is 12 days late, sorry!
  -> Your late fee is 0.00 dollars.

late_fee() alone: 0.05 microseconds a call, free, exact, testable
```

Here a fake model plays the extraction step, so the lab runs offline. With your key, pass `chat=llm.chat`. If the model misreads the days, you can **see** it in the structured data and test for it. That's far easier than finding a wrong sum inside a friendly paragraph. (Your timing will differ by machine.)

> [!tip] A checklist before you add AI
> 1. Could a rule, a lookup table or a database query do this?
> 2. What happens when it's wrong? Who notices?
> 3. Can you build an eval for it?
> 4. What does it cost per month at real traffic (note 80)?
> 5. What's the non-AI fallback when the provider is down (note 74)?

### Ship it

```bash
git add .
git commit -m "Late fees: plain rule with tests; LLM only extracts facts from the message"
git tag v3.5
```

```markdown
## 81 - Two pull requests used AI to compute a fixed fee
- **What broke:** a model memorized the fee table and failed when the fee changed
  (36.2% exact); an LLM did sums the handbook already defines.
- **Fix:** late_fee() as a 4-line rule with 4 tests; the LLM only extracts days_late
  and childrens_item from the member's message.
- **Rule of thumb:** rules if you can write it, ML if you have examples, LLM for language.
```

> [!success] Boss check: release v3.5
> Part 5 is done. Pagebound knows what every AI call **costs** and how long it takes (80), and uses AI **only where it beats plain code** (81). Tag `v3.5`.

## Practice

**1.** Rules, ML or LLM? (a) Is the library open at 18:30 on Saturday? (b) Which members might stop visiting next month? (c) Turn a member's angry email into a polite summary for staff. (d) Spot duplicate member accounts with slightly different spellings.

> [!example]- Answer to question 1
> (a) **Rules**: the hours are written down. (b) **ML**: you have past visit data, and no one can write the rule. (c) **LLM**: messy language in, open text out. (d) Start with **rules** (same email, same birthday), then add a fuzzy match. Bring in ML only if that isn't good enough.

**2.** Why did the "perfect" decision tree score 100% on the test set, and why is that not good news?

> [!example]- Answer to question 2
> There are only about 180 possible inputs, so the test set contained inputs it had already seen, and it memorized the answers. It's a lookup table pretending to be intelligence. It can't adapt when the rule changes, and nobody can read the rule from it.

**3.** A teammate wants to fine-tune a model on the handbook, so it "knows" the rules without RAG. What's the risk?

> [!example]- Answer to question 3
> The rules get baked into the weights. When the handbook changes, the model is wrong until you train again. It also can't cite which section it used, and it may still make things up. RAG reads the current handbook every time and can cite it (note 76).

**4.** When *is* fine-tuning a good idea for Pagebound?

> [!example]- Answer to question 4
> For example, sorting 50,000 support emails a month into 12 fixed categories in Pagebound's own way. A fine-tuned small model could match a big model's accuracy at a fraction of the cost (note 80). You'd need a few hundred labeled examples and an eval to prove it.

**5. Roadmap exercise.** Add the rule "members with more than 10 dollars of unpaid fees cannot borrow" as a function `can_borrow(unpaid_cents)` with tests. Did you need AI?

> [!example]- Answer to question 5
> ```python
> def can_borrow(unpaid_cents):
>     return unpaid_cents <= 1000
>
> def test_can_borrow():
>     assert can_borrow(1000) and not can_borrow(1001)
> ```
> No AI. The handbook says "more than 10 dollars", so exactly 10 dollars is still allowed. A test is the right place to pin down an edge case like this.

## Can You Do This?

- [ ] Choose rules, ML or an LLM for a task, and explain why
- [ ] Explain why a model that "learns" a known rule is a bad idea
- [ ] Split a feature: LLM extracts, code computes
- [ ] Explain fine-tuning, and compare it with prompts and RAG
- [ ] Use the checklist before adding AI to a feature

## Summary

> [!success] Remember
> - **Rules** when you can write it down. **ML** when you have examples. **LLM** for language.
> - A rule can be **tested**. A model can only be **scored**.
> - Often the best design is **both**: the LLM extracts, code computes.
> - **Fine-tuning** teaches style and narrow tasks, not facts. Try prompt, then RAG, then fine-tuning.
> - The cheapest, fastest, safest model call is the one you **don't make**.

**Next:** [[82 AI Final Project]]: put it all together in one release.
