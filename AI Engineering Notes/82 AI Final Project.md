---
title: AI Final Project
tags: [ai-engineering, project, part-6]
aliases: [AI Final Project, AI Release Check, Pagebound v4.0, AI Feature Card]
---

# AI Final Project - Ship Pagebound v4.0

← [[81 When Not to Use AI]] · [[AI Engineering - Start Here|Home]] · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] Your goal
> Season 3 gave Pagebound AI features that **learn, search, answer, act and stay safe**, and you know what each one costs. In this project you pull it together and prove it with **one command**: tests, a retrieval eval, a cost and speed check, and an answer eval. Then you write an **AI feature card**, the AI version of a README, and ship v4.0. This is the project the roadmap's AI card asks for: *a RAG system with an evaluation suite, monitoring and cost tracking*.

## What You Have Built

![[ai-final-architecture.svg]]

| Piece | What it does | Where you learned it |
|---|---|---|
| A model that learns from data | Predicts risky loans better than a hand-written rule | [[69 How Machines Learn]], [[70 Evaluating Models]] |
| Embeddings and vector search | "Books like this" and search by meaning, fast | [[71 Embeddings and Similarity]], [[75 Vector Search]] |
| A safe LLM client | Validated JSON, timeouts, retries, cache, fallback | [[72 How LLMs Work]], [[73 Prompts and Structured Output]], [[74 LLM Calls in Production]] |
| Ask the Librarian (RAG) | Answers from the handbook, with checked citations | [[76 RAG - Ask the Librarian]] |
| A golden set and evals | Quality is a number, guarded in CI | [[77 Evals]] |
| An agent with guardrails | Acts only through checked tools, with the member's "yes" | [[78 Tool Use and Agents]] |
| Defense in depth | A poisoned review can't hurt a member | [[79 AI Security]] |
| Tracing and a cost report | You know what each feature costs and how slow it is | [[80 Cost, Latency and AI Observability]] |
| Rules where rules win | Fees are exact, free and tested | [[81 When Not to Use AI]] |

> [!important] Try it yourself first
> Each step below is something to **do**, then compare with the hints. Commit after each step, as you would on a real team.

## Step by Step

### Step 1 - Take stock

All of Season 3's lab files live in one folder, so run every test at once:

```bash
python -m pytest -q
```

```text
.....................................                                    [100%]
37 passed in 1.28s
```

That's 8 tests from note 73, 4 from 74, 5 from 76, 2 from 77, 5 from 78, 6 from 79, 3 from 80 and 4 from 81. If a file is missing, go back to its note. Each one is a small piece.

### Step 2 - One command that says "ship it"

An AI release needs more than unit tests. The answers change, so you also need a **quality** score, a **cost** and a **speed**. Create `ai_release_check.py`, which checks all four:

> [!example]- ai_release_check.py (new)
> %% embed _tools/ai_labs/82/ai_release_check.py %%
> ```python
> """One command: is Pagebound's AI good enough to tag v4.0? Usage: python ai_release_check.py"""
> import contextlib, glob, io, os, subprocess, sys
> import llm                                     # reads .env, if you have one
> from evals import TEXT, retrieval_hit_rate
> from retriever import chunk_sections
> from test_budget import simulate
> from trace_day import V35
>
> results, skipped = [], []
>
>
> def check(name, ok, detail=""):
>     results.append(ok)
>     print(f"{'PASS' if ok else 'FAIL'}  {name:<44} {detail}")
>
>
> # 1. Plumbing, guardrails, security and the fee rule: every test file in the repo
> tests = subprocess.run([sys.executable, "-m", "pytest", "-q", *sorted(glob.glob("test_*.py"))],
>                        capture_output=True, text=True)
> check("all tests pass", tests.returncode == 0, tests.stdout.strip().splitlines()[-1])
>
> # 2. Retrieval quality (note 77): free, no model needed
> top1, top3 = (retrieval_hit_rate(chunk_sections(TEXT), k) for k in (1, 3))
> check("retrieval: right section in top 3 >= 95%", top3 >= 0.95,
>       f"top-1 {top1:.0%}, top-3 {top3:.0%}")
>
> # 3. Cost and speed on a simulated day (note 80)
> day = simulate(V35)
> month = sum(r["cost"] for r in day) * 30
> ms = sorted(r["ms"] for r in day if r["feature"] == "librarian")
> check("cost: under $150 a month", month < 150, f"${month:.0f} a month (simulated)")
> check("speed: librarian p95 under 5 s", ms[int(len(ms) * 0.95)] < 5000,
>       f"p95 {ms[int(len(ms) * 0.95)]:,} ms (simulated)")
>
> # 4. Answer quality with the real model (notes 76-77): must beat the 62% baseline clearly
> if os.environ.get("LLM_API_KEY"):
>     from evals import run_answers
>     from rag import ask
>     with contextlib.redirect_stdout(io.StringIO()):      # keep the report short
>         score = run_answers(ask)
>     check("answers: golden set >= 80%", score >= 0.80, f"{score:.0%} (baseline 62%)")
> else:
>     skipped.append("answer eval")
>     print(f"SKIP  {'answers: golden set >= 80%':<44} needs LLM_API_KEY in .env")
>
> verdict = "PASS" if all(results) else "FAIL"
> note = f" ({', '.join(skipped)} skipped: run it before you tag)" if skipped else ", tag v4.0"
> print(f"\nAI RELEASE CHECK: {verdict}{note if verdict == 'PASS' else ''}")
> sys.exit(0 if all(results) else 1)
> ```

```text
$ python ai_release_check.py
PASS  all tests pass                               37 passed in 1.31s
PASS  retrieval: right section in top 3 >= 95%     top-1 86%, top-3 100%
PASS  cost: under $150 a month                     $130 a month (simulated)
PASS  speed: librarian p95 under 5 s               p95 4,590 ms (simulated)
SKIP  answers: golden set >= 80%                   needs LLM_API_KEY in .env

AI RELEASE CHECK: PASS (answer eval skipped: run it before you tag)
```

Notice the **SKIP**. Without a key, the check can't score real answers, and it **says so** instead of pretending. With your key in `.env`, the same command runs the golden set through the real librarian:

```text
$ python ai_release_check.py      (with your key)
<!-- OUTPUT: ai_release_check_real -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

> [!success] One command, the whole story
> **Tests** guard the plumbing and the guardrails. The **retrieval eval** guards what the model reads. **Cost and speed** guard the budget and the member's patience. The **answer eval** guards what the member actually sees.

### Step 3 - Prove the check can fail

A check that always passes proves nothing. Play a teammate who "simplifies" the code: in `trace_day.py`, set `"cache_summaries": False` in `V35`. Run the check again:

```text
$ python ai_release_check.py
FAIL  all tests pass                               1 failed, 36 passed in 1.79s
PASS  retrieval: right section in top 3 >= 95%     top-1 86%, top-3 100%
PASS  cost: under $150 a month                     $146 a month (simulated)
PASS  speed: librarian p95 under 5 s               p95 4,543 ms (simulated)
SKIP  answers: golden set >= 80%                   needs LLM_API_KEY in .env

AI RELEASE CHECK: FAIL
```

Look closely: the **cost** check still passed, at $146, just under the budget, because the small model makes each summary cheap. On its own, it would have let the change through. The cache **test** from note 80 caught it. That's why you want both: a budget for the total, and tests for the decisions that keep it low.

Undo the change and run the check again until it passes.

### Step 4 - Write the AI feature card

A **feature card** (also called a *model card* or *system card*) tells people what an AI feature does, what data it uses, how good it is, what it costs, and where it fails. Write one for each AI feature. Here is the librarian's, with the numbers from this season:

> [!example]- AI_CARD.md (new)
> %% embed _tools/ai_labs/82/AI_CARD.md %%
> ```markdown
> # AI feature card: Ask the Librarian
>
> **What it does:** answers members' questions about library rules, from the handbook, with citations.
> **What it doesn't do:** compute fees (a rule does, `fees.py`), or reserve books (the agent does, with the member's "yes").
>
> | | |
> |---|---|
> | Model | `LLM_MODEL` from `.env`, temperature 0 |
> | Data sent to the provider | the question and the top 3 handbook sections. No member data at all |
> | Tools it may use | none (least privilege) |
> | Retrieval quality | right section in top 3: 100%, top 1: 86% (14 golden questions) |
> | Answer quality | (run `eval_rag.py` with your key, and write the score here) |
> | Cost and speed | whole AI bill about $130 a month; librarian p95 about 4.6 s (simulated day, example prices) |
> | When the provider fails | not wired yet: wrap the call in note 74's retries and fallback (stretch goal) |
> | Security | answers only from the staff-edited handbook; citations checked; logs hold tokens, not prompts |
> | Known limits | English only; only knows the handbook; may say "I don't know" when the words differ from the handbook's |
> | Owner, and how to report a problem | (your name) · open an issue with the trace's request id |
> ```

Two rows are honest gaps: the answer score (needs your key) and the provider fallback (not wired in yet). A card that admits its gaps is worth more than one that hides them. It's also how you'd answer an auditor, or a member who asks *"what do you do with my data?"*

### Step 5 - Update the README

Add a short **AI** section to Pagebound's README:
- which features use AI, linking each one to its card
- how to set up `.env` (and that it is never committed)
- how to run `python ai_release_check.py`
- what works without a key, and what doesn't

### Step 6 - Ship v4.0

```bash
python ai_release_check.py
git add .
git commit -m "Pagebound v4.0: AI features with evals, guardrails and a cost report"
git tag v4.0
git push --tags
```

Then read `LOG.md` from top to bottom. Season 3 added a story with a number for almost every note:

![[ai-season3-results.svg]]

> [!tip] In an interview
> "Tell me about an AI feature you built" has an answer with **numbers**: *"Our librarian answered from a handbook with citations. I built a 16-question golden set, so retrieval was measured: the right section came top-3 every time. Tracing showed review summaries were 74% of the bill, so I cached them, and cost fell from $534 to $130 a month. A poisoned review test proves members never see an outside link."* Most candidates can say "I used an LLM". Few can say how they measured it.

## Stretch Goals

- [ ] Wire note 74's `ResilientLLM` into the librarian, so a provider outage gives a polite fallback. Update the card.
- [ ] Switch retrieval to real AI embeddings (note 75) and compare the retrieval eval. Keep whichever scores higher.
- [ ] Run the golden set on two models (or two providers) and fill in a table: score, cost per answer, p95. Choose with data.
- [ ] Add an `outcome` field to every trace line, and alert when blocked or fallback answers jump (notes 79-80).
- [ ] Add 10 new golden questions in *your own words*, and see where retrieval breaks.
- [ ] Write a red-team file of 10 injection wordings, and turn each one into a security test.
- [ ] Train and deploy one small model from scratch (the late-return model, behind an API), as the roadmap card suggests.

## When You Finish the AI Track

You can now build AI features the way a careful engineer builds anything else: tested, measured, secure, affordable, and only where AI is the right tool. Tick off part 4 of the roadmap's [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|AI and Machine Learning Engineering Path]] card, and use AI tools in your daily work as the [[Software Engineering Roadmap#AI-Assisted Software Engineering|AI-Assisted Software Engineering]] card describes.

This track covered **AI application engineering** and the **basics of ML**. The roadmap card goes further:
- **Deep learning:** neural networks, PyTorch and transformers. Start with fast.ai or Karpathy's *Zero to Hero* (links on the card).
- **MLOps:** experiment tracking, model serving, drift monitoring. Your tracing from note 80 is the first step.

Whatever you build next, keep the season's habit: **measure first, then decide.**

← [[81 When Not to Use AI]] · [[AI Engineering - Start Here|Home]]
