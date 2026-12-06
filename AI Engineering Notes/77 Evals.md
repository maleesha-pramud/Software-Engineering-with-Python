---
title: Evals
tags: [ai-engineering, evals, testing, part-3]
aliases: [Evals, Evaluation, Golden Set, LLM as a Judge, Retrieval Eval, AI Testing]
---

# Evals

← [[76 RAG - Ask the Librarian]] · [[AI Engineering - Start Here|Home]] · **Next:** [[78 Tool Use and Agents]] → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Build an **eval**: a fixed set of questions with known good answers (a **golden set**), a script that scores your system on it, and a **quality gate** in CI. You'll score retrieval and answers separately, compare against a **baseline**, and use the numbers to make decisions instead of guessing.

> [!bug] Incident Card · Pagebound Season 3
> **Monday, 10:00.** A teammate wants to "improve" the librarian: switch to smaller chunks, a different model, and a new prompt, all in one pull request. You ask: *"Is it better?"* The answer: *"I tried five questions and it looked fine."*
>
> Last week's version also "looked fine", until the refund complaint.
>
> **Your job:** replace "looked fine" with a number that anyone can re-run.

## Lab 1 - Break It

*About 15 minutes.* Before judging any AI version, measure a **baseline**: the simplest thing that could work, just as in [[69 How Machines Learn]]. This one uses no LLM at all. It finds the best section, then returns the sentence that shares the most words with the question.

First, the **golden set**: 16 questions, each with the facts a right answer must contain. Two are out of scope, so the right answer is "I don't know".

> [!example]- golden.json (new)
> %% embed _tools/ai_labs/77/golden.json %%
> ```
> [
>   {"q": "How much is the late fee per day?", "section": "Late fees", "must": [["20 cents"]]},
>   {"q": "What is the most I can be charged in late fees for one book?", "section": "Late fees", "must": [["5 dollars", "$5"]]},
>   {"q": "Do children's books get late fees?", "section": "Late fees", "must": [["no late fees", "no fees", "not"]]},
>   {"q": "How many books can I borrow at once?", "section": "Borrowing", "must": [["8", "eight"]]},
>   {"q": "How long can I keep a short loan book?", "section": "Borrowing", "must": [["7 days", "seven days"]]},
>   {"q": "How many times can I renew a loan?", "section": "Renewals", "must": [["2", "two"]]},
>   {"q": "If I find a book I lost, do I get my money back?", "section": "Lost or damaged items", "must": [["60 days"], ["processing fee"]]},
>   {"q": "How long do you hold a reserved book for me?", "section": "Reservations", "must": [["7 days", "seven days"]]},
>   {"q": "Are you open on Sunday?", "section": "Opening hours", "must": [["closed"]]},
>   {"q": "What time do you close on Saturday?", "section": "Opening hours", "must": [["17:00", "5 pm", "5pm"]]},
>   {"q": "Can e-books be late?", "section": "Digital services", "must": [["never", "no late fees", "automatically"]]},
>   {"q": "Do you keep a list of every book I ever borrowed?", "section": "Privacy", "must": [["30 days"], ["deleted"]]},
>   {"q": "Can my 10-year-old get her own card?", "section": "Membership", "must": [["parent", "guardian"]]},
>   {"q": "How long can I book a study room for?", "section": "Events and rooms", "must": [["3 hours", "three hours"]]},
>   {"q": "Do you sell coffee?", "section": null, "must": [["I don't know"]]},
>   {"q": "Who won the football match last night?", "section": null, "must": [["I don't know"]]}
> ]
> ```

`"must": [["60 days"], ["processing fee"]]` means "the answer must mention 60 days **and** the processing fee". `[["5 dollars", "$5"]]` means "either way of writing it is fine".

> [!example]- evals.py (new: the scoring code)
> %% embed _tools/ai_labs/77/evals.py %%
> ```python
> """Score a question-answering system against the golden set.
> Two kinds of eval: did we FIND the right section? Is the ANSWER right?"""
> import json, re
> from retriever import Retriever
>
> GOLDEN = json.load(open("golden.json"))
> TEXT = open("policies.md").read()
>
>
> FLAT = re.sub(r"\s+", " ", TEXT)
>
>
> def section_span(name):
>     start = FLAT.find("## " + name)
>     end = FLAT.find("## ", start + 3)
>     return start, (end if end != -1 else len(FLAT))
>
>
> def is_hit(chunk, golden):
>     """A hit: the chunk comes from the right section AND holds the key fact."""
>     flat = re.sub(r"\s+", " ", chunk).strip()
>     pos = FLAT.find(flat)
>     start, end = section_span(golden["section"])
>     overlaps = pos < end and pos + len(flat) > start
>     return overlaps and any(opt.lower() in flat.lower() for opt in golden["must"][0])
>
>
> def retrieval_hit_rate(chunks, k):
>     """Share of in-scope questions where one of the top k chunks is a hit."""
>     r = Retriever(chunks)
>     cases = [g for g in GOLDEN if g["section"]]
>     hits = sum(any(is_hit(text, g) for text, _ in r.search(g["q"], k)) for g in cases)
>     return hits / len(cases)
>
>
> def answer_ok(answer, golden):
>     """Every group in 'must' needs at least one of its options in the answer."""
>     a = answer.lower()
>     return all(any(opt.lower() in a for opt in group) for group in golden["must"])
>
>
> def run_answers(ask):
>     results = [(g, ask(g["q"])) for g in GOLDEN]
>     for g, a in results:
>         mark = "PASS" if answer_ok(a, g) else "FAIL"
>         print(f"{mark}  {g['q'][:52]:<52} -> {a[:70]}")
>     score = sum(answer_ok(a, g) for g, a in results) / len(results)
>     print(f"\nAnswer score: {score:.0%} ({sum(answer_ok(a, g) for g, a in results)}"
>           f" of {len(results)})")
>     return score
> ```

> [!example]- baseline.py (new)
> %% embed _tools/ai_labs/77/baseline.py %%
> ```python
> """Lab 1: a simple answerer with no LLM, and its eval score.
> It returns the sentence from the best chunk that shares the most words with the question."""
> import re
> from evals import TEXT, run_answers
> from retriever import Retriever, chunk_sections
>
> retriever = Retriever(chunk_sections(TEXT))
> STOP = {"the", "a", "i", "my", "do", "you", "can", "how", "is", "what", "of", "for", "to", "get"}
>
> def words(s):
>     return set(re.findall(r"[a-z0-9']+", s.lower())) - STOP
>
> def baseline_ask(question):
>     chunk, score = retriever.search(question, k=1)[0]
>     if score < 0.1:
>         return "I don't know. Please ask at the desk."
>     sentences = re.split(r"(?<=\.)\s+", chunk.split("\n", 2)[-1])
>     return max(sentences, key=lambda s: len(words(s) & words(question)))
>
> run_answers(baseline_ask)
> ```

```text
$ python baseline.py
PASS  How much is the late fee per day?                    -> Late fees are 20 cents per day for each overdue item.
PASS  What is the most I can be charged in late fees for o -> The most you will be charged for one item is 5 dollars.
PASS  Do children's books get late fees?                   -> Children's items have no late fees.
PASS  How many books can I borrow at once?                 -> Members can borrow up to 8 items at a time.
PASS  How long can I keep a short loan book?               -> Books marked "short loan" can be kept for 7 days.
PASS  How many times can I renew a loan?                   -> You can renew a loan up to 2 times, online or at the desk, if nobody e
PASS  If I find a book I lost, do I get my money back?     -> If you find the item within 60 days, we refund the replacement price b
FAIL  How long do you hold a reserved book for me?         -> Children's cards can hold up to 5 items.
FAIL  Are you open on Sunday?                              -> The main branch is open Monday to Friday from 9:00 to 20:00, and Satur
PASS  What time do you close on Saturday?                  -> The main branch is open Monday to Friday from 9:00 to 20:00, and Satur
FAIL  Can e-books be late?                                 -> Late fees are 20 cents per day for each overdue item.
FAIL  Do you keep a list of every book I ever borrowed?    -> We keep a record of what you borrow only while the item is on loan, pl
FAIL  Can my 10-year-old get her own card?                 -> A membership card lasts three years and is renewed free of charge.
PASS  How long can I book a study room for?                -> Study rooms can be booked for up to 3 hours a day, up to one week ahea
FAIL  Do you sell coffee?                                  -> We never share or sell your borrowing history.
PASS  Who won the football match last night?               -> I don't know. Please ask at the desk.

Answer score: 62% (10 of 16)
```

> [!bug] Now we can see the failures
> Five questions didn't fail randomly. Each one has a reason you can find:
> - "hold a reserved book" matched **Borrowing** ("hold up to 5 items"): a **retrieval** failure.
> - "Can e-books be late?" matched **Late fees**: also retrieval.
> - "Are you open on Sunday?" found the right section, but the sentence about Sundays is the next one: an **answer** failure.
> - "Do you sell coffee?" matched the word "sell" in the Privacy section: the system didn't know it should say "I don't know".
>
> Five handpicked questions would never have shown you this.

## The Big Idea

### Tests check the plumbing. Evals score the quality.

You already test the code around the model: parsing, retries, citations (notes 73, 74, 76). Those tests pass or fail, because the code either does the right thing or it doesn't. But "is the answer good?" isn't pass/fail. The same question can get different wording each run. So you **score** it over many cases.

![[ai-eval-kinds.svg]]

An **eval** has three parts:

1. A **golden set**: inputs plus what a good output must contain. Write these by hand, from real member questions. Include tricky and out-of-scope ones.
2. A **scorer**: code that checks each output. Simple checks (must contain "20 cents") are best when they work. For fuzzy qualities like "is it polite and complete?", you can ask a second model to grade the answer. That's called **LLM-as-a-judge**: useful, but check the judge against your own judgement on a sample.
3. A **report**: one number to compare, and the list of failures to read.

### Score each stage separately

RAG has two stages, and they fail differently. If the right section was never **retrieved**, no prompt can fix it. So score retrieval on its own. It needs no LLM, so it's free and fast:

- **Retrieval hit rate @k:** for how many questions is the right section in the top *k* chunks?
- **Answer score:** for how many is the final answer right?

### An eval is a regression test for quality

Once you have a number, put a minimum in CI ([[49 Continuous Integration and Delivery]]). Then nobody can merge a change that makes the librarian worse without the build going red, just as unit tests guard behaviour ([[47 Integration Testing]]).

## Lab 2 - Fix It

*About 20 minutes.*

### Step 1: retrieval eval, to compare chunking

> [!example]- eval_retrieval.py (new)
> %% embed _tools/ai_labs/77/eval_retrieval.py %%
> ```python
> """Lab 2, step 1: which chunking finds the right section most often?"""
> from evals import TEXT, retrieval_hit_rate
> from retriever import chunk_fixed, chunk_sections
>
> print("chunking               top-1   top-3")
> for name, chunks in [("fixed 200 characters", chunk_fixed(TEXT, 200)),
>                      ("fixed 500 characters", chunk_fixed(TEXT, 500)),
>                      ("one per section", chunk_sections(TEXT))]:
>     print(f"{name:<21}  {retrieval_hit_rate(chunks, 1):>5.0%}   {retrieval_hit_rate(chunks, 3):>5.0%}")
> ```

```text
$ python eval_retrieval.py
chunking               top-1   top-3
fixed 200 characters     43%     79%
fixed 500 characters     79%    100%
one per section          86%    100%
```

![[ai-retrieval-scores.svg]]

Now the teammate's "smaller chunks" idea has a number: **200-character chunks lose 21 points at top 3.** Decision made, no argument needed. The table also shows why note 76 sends **3** sources: the right section is first only 86% of the time, but always in the top 3.

### Step 2: a quality gate in CI

> [!example]- test_quality.py (new)
> %% embed _tools/ai_labs/77/test_quality.py %%
> ```python
> """A quality gate for CI: fail the build if retrieval gets worse.
> Usage: python -m pytest -q test_quality.py"""
> from evals import TEXT, retrieval_hit_rate
> from retriever import chunk_fixed, chunk_sections
>
> MIN_HIT_RATE_TOP3 = 0.95
>
>
> def test_section_chunking_meets_the_bar():
>     assert retrieval_hit_rate(chunk_sections(TEXT), k=3) >= MIN_HIT_RATE_TOP3
>
>
> def test_the_gate_would_catch_a_bad_change():
>     # If someone switched to 200-character chunks, this is what CI would see.
>     assert retrieval_hit_rate(chunk_fixed(TEXT, 200), k=3) < MIN_HIT_RATE_TOP3
> ```

```text
$ python -m pytest -v test_quality.py
test_quality.py::test_section_chunking_meets_the_bar PASSED              [ 50%]
test_quality.py::test_the_gate_would_catch_a_bad_change PASSED           [100%]
============================== 2 passed in 1.04s ==============================
```

The second test proves the gate works: with 200-character chunks, CI would fail.

### Step 3: score the real librarian

Run the same golden set against the RAG librarian from note 76, and compare it with the baseline's 62%:

> [!example]- eval_rag.py (new)
> %% embed _tools/ai_labs/77/eval_rag.py %%
> ```python
> """Lab 2, step 2: score the real RAG librarian from note 76 on the same golden set."""
> from evals import run_answers
> from rag import ask
>
> run_answers(ask)
> ```

```text
$ python eval_rag.py
<!-- OUTPUT: eval_rag -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

Read **every FAIL**, not just the score. A fail can mean the system is wrong, or that your golden answer is too strict (for example, it said "five dollars" and you only accepted "5 dollars"). Fix whichever is wrong.

> [!warning] Evals cost tokens
> Each answer-eval run sends 16 questions to the model. That's cheap here, but a 500-question eval on every commit is not. Run the free **retrieval** eval and unit tests on every commit, and the **answer** eval before each release, or nightly.

> [!info]- LLM-as-a-judge, in a few lines (not run yet)
> ```python
> JUDGE = """You grade a library assistant. Given the QUESTION, the SOURCES and the
> ANSWER, reply with JSON: {"correct": true/false, "reason": "..."}.
> "correct" means every fact in the ANSWER is supported by the SOURCES."""
>
> def judge(question, sources, answer):
>     reply = llm.chat([{"role": "system", "content": JUDGE},
>                       {"role": "user", "content": f"QUESTION: {question}\n"
>                        f"SOURCES: {sources}\nANSWER: {answer}"}],
>                      temperature=0, json_mode=True)
>     return parse_and_validate(reply["text"])   # validate it, as in note 73
> ```
> Use it for qualities a string check can't see, such as "does the answer claim anything the sources don't say?". Grade 20 answers yourself too, and check that the judge agrees with you.

```bash
git add .
git commit -m "Evals: golden set, retrieval hit rate, quality gate in CI"
git tag v3.3
```

```markdown
## 77 - "It looked fine" was our only test
- **What broke:** Changes to chunking, model and prompt were judged on 5 handpicked questions.
- **Fix:** 16-question golden set; baseline 62%; retrieval hit rate @1/@3 per chunking; CI gate at 95% @3.
- **Decision from data:** keep section chunks (86% / 100%); 200-char chunks drop to 43% / 79%.
```

> [!success] Boss check: release v3.3
> Part 3 is done. Pagebound **searches by meaning** (75), **answers from its own handbook** with citations (76), and **measures** its quality with a gate in CI (77). Tag `v3.3`.

## Practice

**1. Write golden cases.** Write two golden-set entries for the Reservations section: one normal question and one tricky one.

> [!example]- Answer to question 1
> `{"q": "How many books can I reserve?", "section": "Reservations", "must": [["5", "five"]]}` and a tricky one: `{"q": "Is there a charge to put a book on hold?", "section": "Reservations", "must": [["free", "no charge"]]}`. The tricky one uses different words ("hold", "charge") from the handbook ("reserve", "free").

**2. Which stage failed?** The librarian says "I don't know" to "When do you close on Fridays?". Retrieval eval says Opening hours **was** in the top 3. Where is the bug?

> [!example]- Answer to question 2
> In **generation**: the right source was in the prompt, but the model didn't use it. Look at the prompt and the rules (maybe "two sentences" or the "I don't know" rule is too strong), and try the change on the whole golden set, not just this question.

**3. Too strict?** A golden answer requires "17:00". The model said "5 pm". The eval says FAIL. What do you do?

> [!example]- Answer to question 3
> The answer is right; the golden case is too strict. Add accepted forms: `[["17:00", "5 pm", "5pm", "5:00 pm"]]`. Always read failures, because some are bugs in the eval itself.

**4. Why a baseline?** The new RAG librarian scores 81%. Why is it useful to know the no-LLM baseline scored 62%?

> [!example]- Answer to question 4
> It shows how much the LLM actually adds (here, 19 points), which you can weigh against its cost and risks. If an LLM version only matched the baseline, the simple version would be the better choice (note 81).

**5. Roadmap exercise.** Add your two golden cases from question 1 to `golden.json` and run `eval_retrieval.py`. Did the "section chunks" top-1 score change?

> [!example]- Answer to question 5
> It depends on your wording. Words the handbook also uses ("reserve") usually retrieve the right section. Different words ("hold", "charge") may not, and the top-1 score drops. That's a signal to try AI embeddings for retrieval (note 75), and to measure whether they really help.

## Can You Do This?

- [ ] Explain the difference between a test and an eval
- [ ] Write a golden set with normal, tricky and out-of-scope questions
- [ ] Score retrieval and answers separately
- [ ] Measure a baseline before judging an AI version
- [ ] Add a quality gate to CI
- [ ] Explain LLM-as-a-judge and its risk

## Summary

> [!success] Remember
> - **Tests** check the plumbing (pass/fail). **Evals** score the quality (a number).
> - A **golden set** of real, tricky and out-of-scope questions beats "it looked fine".
> - Score **retrieval** (free) and **answers** (costs tokens) separately.
> - Always compare with a **baseline**, and **read every failure**.
> - Put a minimum score in **CI**, so quality can't silently get worse.

**Next:** [[78 Tool Use and Agents]]: let the model call your API, safely.
