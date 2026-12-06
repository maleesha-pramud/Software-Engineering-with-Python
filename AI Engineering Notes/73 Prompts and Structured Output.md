---
title: Prompts and Structured Output
tags: [ai-engineering, llm, prompting, part-2]
aliases: [Prompts and Structured Output, Prompt Engineering, Structured Output, JSON Mode, Output Validation, System Prompt]
---

# Prompts and Structured Output

← [[72 How LLMs Work]] · [[AI Engineering - Start Here|Home]] · **Next:** [[74 LLM Calls in Production]] → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Write a prompt like a small spec, ask the model for **JSON**, and treat its reply like **untrusted user input**: find it, validate it, retry once with the error, and hand over to a human if it still fails. You'll test all of it **offline**, with a fake model.

> [!bug] Incident Card · Pagebound Season 3
> **Wednesday, 14:00.** Librarians add new books by typing messy notes like *"NEW ARRIVAL!!! dracula - stoker, bram (1897). 418 pp"*. A teammate built an AI helper that turns the note into a database row.
>
> It worked in the demo. In the first hour of real use it crashed twice, and once it saved a book with genre **"Gothic"** (not one of our genres) and pages **"about 400"** (not a number). The genre filter on the website now hides that book.
>
> **Your job:** make the AI helper safe to put between a person and your database.

## Lab 1 - Break It

*About 10 minutes.* Copy the two new starter files into your folder: `fake_llm.py` (from [[Pagebound - Season 3]]) and the updated `llm.py`.

### Step 1: the prototype

> [!example]- extract_naive.py (new)
> %% embed _tools/ai_labs/73/extract_naive.py %%
> ```python
> """Lab 1, step 1: the prototype. A librarian pastes a messy blurb; we want a row."""
> import json
> import llm
>
> BLURB = """NEW ARRIVAL!!! dracula - stoker, bram (1897). Our copy: 418 pp, paperback.
> Spooky Victorian vampire tale told through letters & diary entries. Great for October!"""
>
> reply = llm.chat(f"Get the title, author, genre and pages from this text as JSON:\n{BLURB}")
> print("Model said:\n" + reply["text"])
> book = json.loads(reply["text"])          # the prototype trusts it completely
> print("Saved:", book)
> ```

```text
$ python extract_naive.py
<!-- OUTPUT: extract_naive -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

Run it a few times. Sometimes it works. Sometimes the model adds a friendly sentence first, or wraps the JSON in a Markdown code fence, and `json.loads` crashes.

### Step 2: four kinds of reply

Real models give replies like these four. This script needs no key: it feeds each one to `json.loads`.

> [!example]- messy_replies.py (new)
> %% embed _tools/ai_labs/73/messy_replies.py %%
> ```python
> """Lab 1, step 2: four kinds of reply that models often give, fed to json.loads.
> (Written by hand to show each kind. Runs offline.)"""
> import json
>
> replies = {
>     "clean": '{"title": "Dracula", "author": "Bram Stoker", "genre": "horror", "pages": 418}',
>     "chatty": 'Sure! Here is the book as JSON:\n{"title": "Dracula", "author": "Bram Stoker", '
>               '"genre": "horror", "pages": 418}',
>     "fenced": '```json\n{"title": "Dracula", "author": "Bram Stoker", "genre": "horror", '
>               '"pages": 418}\n```',
>     "wrong values": '{"title": "Dracula", "author": "Bram Stoker", "genre": "Gothic", '
>                     '"pages": "about 400"}',
> }
>
> for name, text in replies.items():
>     try:
>         book = json.loads(text)
>         print(f"{name:<13} parsed: genre={book['genre']!r}, pages={book['pages']!r}")
>     except json.JSONDecodeError as e:
>         print(f"{name:<13} CRASH: {e}")
> ```

```text
$ python messy_replies.py
clean         parsed: genre='horror', pages=418
chatty        CRASH: Expecting value: line 1 column 1 (char 0)
fenced        CRASH: Expecting value: line 1 column 1 (char 0)
wrong values  parsed: genre='Gothic', pages='about 400'
```

> [!bug] The crash is not the worst one
> Two replies crash, which is loud and easy to notice. The **fourth** parses fine, and puts bad data into your database **silently**. That's the bug from the Incident Card.

## The Big Idea

### A prompt is a spec

The model only knows what you tell it. A vague request gets a vague answer. Write the prompt the way you'd write a clear ticket or API doc ([[65 Technical Communication]]):

![[ai-prompt-anatomy.svg]]

- **Role**: what job the model is doing.
- **Rules**: exact keys, allowed values, what to do when something is missing (`null`).
- **Format**: "the JSON object only".
- **One example**: showing beats telling. A prompt with examples is called **few-shot**.
- Put the stable rules in the `system` message and the changing data in the `user` message.

### Ask for structure

Most APIs have a **JSON mode**: you ask for `{"type": "json_object"}` and the API pushes the model to reply with JSON only. Our `llm.chat(..., json_mode=True)` sets it. Some APIs go further and accept a full **schema**. Both help a lot. **Neither guarantees the values are right**: JSON mode can still give you `"genre": "Gothic"`.

### Model output is user input

You learned in [[45 Security Fundamentals]] and [[46 OWASP Top 10]] to never trust input from outside. Model output **is** outside input: it comes from a system you don't control, and it changes from run to run. So:

![[ai-validate-loop.svg]]

1. **Find** the JSON (skip any chat or fences).
2. **Validate** every field: keys, types, allowed values, ranges.
3. If it's bad, **retry once**, and tell the model exactly what was wrong. Models fix their own mistakes well when you show them the error.
4. If it's still bad, **don't guess**. Send it to a person.

## Lab 2 - Fix It

*About 20 minutes.* Here's the safe version. Read `parse_book` closely: it's ordinary validation code, nothing AI about it.

> [!example]- extract.py (new)
> %% embed _tools/ai_labs/73/extract.py %%
> ```python
> """Lab 2: a clear prompt, JSON mode, and validation with one retry."""
> import json, re
> import llm
>
> GENRES = ["romance", "horror", "mystery", "science fiction", "adventure",
>           "children", "classic", "philosophy"]
>
> SYSTEM = f"""You turn messy book notes into one JSON object for a library database.
>
> Rules:
> - Keys: "title", "author", "genre", "pages". No other keys.
> - "title": the book title in normal title case.
> - "author": "First Last".
> - "genre": exactly one of {GENRES}.
> - "pages": a whole number, or null if the text doesn't say.
> - Reply with the JSON object only. No other text.
>
> Example input: "treasure island by r.l. stevenson, 292 pages, pirates!!"
> Example output: {{"title": "Treasure Island", "author": "Robert Louis Stevenson", "genre": "adventure", "pages": 292}}"""
>
>
> class BadBook(ValueError):
>     pass
>
>
> def parse_book(text):
>     """Never trust model output: check it like user input (note 45)."""
>     match = re.search(r"\{.*\}", text, re.S)       # ignore chat and ``` fences
>     if not match:
>         raise BadBook("no JSON object found")
>     try:
>         book = json.loads(match.group())
>     except json.JSONDecodeError as e:
>         raise BadBook(f"not valid JSON: {e}")
>     if set(book) != {"title", "author", "genre", "pages"}:
>         raise BadBook(f"wrong keys: {sorted(book)}")
>     if not isinstance(book["title"], str) or not book["title"].strip():
>         raise BadBook("title must be a non-empty string")
>     if book["genre"] not in GENRES:
>         raise BadBook(f"genre {book['genre']!r} is not one of {GENRES}")
>     if book["pages"] is not None and not (isinstance(book["pages"], int)
>                                           and 1 <= book["pages"] <= 5000):
>         raise BadBook(f"pages must be a whole number 1-5000 or null, got {book['pages']!r}")
>     return book
>
>
> def extract(blurb, chat=llm.chat):
>     messages = [{"role": "system", "content": SYSTEM},
>                 {"role": "user", "content": blurb}]
>     for attempt in (1, 2):
>         reply = chat(messages, temperature=0, json_mode=True)
>         try:
>             return parse_book(reply["text"])
>         except BadBook as e:
>             print(f"  attempt {attempt} rejected: {e}")
>             # Show the model its mistake, and ask once more.
>             messages += [{"role": "assistant", "content": reply["text"]},
>                          {"role": "user", "content": f"That was invalid: {e}. "
>                                                      "Reply with corrected JSON only."}]
>     raise BadBook("gave up after 2 attempts: send to a librarian to fill in by hand")
>
>
> if __name__ == "__main__":
>     for blurb in [
>         "NEW ARRIVAL!!! dracula - stoker, bram (1897). Our copy: 418 pp, paperback. "
>         "Spooky Victorian vampire tale told through letters & diary entries.",
>         "the time machine, hg wells. a traveller goes to the year 802,701.",
>         "Recipe: 2 eggs, 1 cup flour, mix well.",
>     ]:
>         print(f"Blurb: {blurb[:60]}...")
>         try:
>             print("  saved:", extract(blurb))
>         except BadBook as e:
>             print("  NOT saved:", e)
> ```

Notice `extract(blurb, chat=llm.chat)`. The model is passed in as a parameter. That's **dependency injection**, from [[42 SOLID Principles]]. It lets the tests pass in a **fake** model, so they run offline, instantly and for free, and give the same result every time.

> [!example]- test_extract.py (new)
> %% embed _tools/ai_labs/73/test_extract.py %%
> ```python
> """Tests that run offline: the fake LLM plays the model. Usage: python -m pytest -q"""
> import pytest
> from extract import BadBook, extract, parse_book
> from fake_llm import FakeLLM
>
> GOOD = '{"title": "Dracula", "author": "Bram Stoker", "genre": "horror", "pages": 418}'
>
>
> def test_fenced_json_is_accepted():
>     assert parse_book("```json\n" + GOOD + "\n```")["pages"] == 418
>
>
> def test_chatty_reply_is_accepted():
>     assert parse_book("Sure! Here it is:\n" + GOOD)["genre"] == "horror"
>
>
> @pytest.mark.parametrize("bad", [
>     '{"title": "Dracula", "author": "Bram Stoker", "genre": "Gothic", "pages": 418}',
>     '{"title": "Dracula", "author": "Bram Stoker", "genre": "horror", "pages": "about 400"}',
>     '{"title": "Dracula", "genre": "horror", "pages": 418}',
>     "I could not find a book in that text.",
> ])
> def test_bad_replies_are_rejected(bad):
>     with pytest.raises(BadBook):
>         parse_book(bad)
>
>
> def test_one_retry_fixes_a_bad_reply():
>     fake = FakeLLM(replies=[GOOD.replace("horror", "Gothic"), GOOD])
>     assert extract("dracula blurb", chat=fake.chat)["genre"] == "horror"
>     assert fake.calls == 2
>
>
> def test_gives_up_after_two_bad_replies():
>     fake = FakeLLM(replies=["no idea"])
>     with pytest.raises(BadBook, match="gave up"):
>         extract("a recipe", chat=fake.chat)
>     assert fake.calls == 2
> ```

```text
$ python -m pytest -v test_extract.py
test_extract.py::test_fenced_json_is_accepted PASSED                     [ 12%]
test_extract.py::test_chatty_reply_is_accepted PASSED                    [ 25%]
test_extract.py::test_bad_replies_are_rejected[{"title": "Dracula", "author": "Bram Stoker", "genre": "Gothic", "pages": 418}] PASSED [ 37%]
test_extract.py::test_bad_replies_are_rejected[{"title": "Dracula", "author": "Bram Stoker", "genre": "horror", "pages": "about 400"}] PASSED [ 50%]
test_extract.py::test_bad_replies_are_rejected[{"title": "Dracula", "genre": "horror", "pages": 418}] PASSED [ 62%]
test_extract.py::test_bad_replies_are_rejected[I could not find a book in that text.] PASSED [ 75%]
test_extract.py::test_one_retry_fixes_a_bad_reply PASSED                 [ 87%]
test_extract.py::test_gives_up_after_two_bad_replies PASSED              [100%]
============================== 8 passed in 0.06s ==============================
```

All four kinds of reply from Lab 1 are now handled: the chatty and fenced ones are cleaned, and the wrong values are rejected. Now run it against the real model, with three blurbs: two books and one recipe that someone pasted by mistake.

```text
$ python extract.py
<!-- OUTPUT: extract -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

> [!success] Safe to put in front of the database
> Good rows are saved. Bad ones are fixed once or handed to a librarian. Nothing bad gets in silently.

> [!tip] Test what you own
> The tests check **your** code: parsing, validation, retry and giving up. They don't check whether the model is clever. That's a different kind of test, called an **eval**, and it gets its own note (77).

```bash
git add .
git commit -m "Book extraction: prompt spec, JSON mode, validation, one retry"
```

```markdown
## 73 - The AI helper saved "Gothic" and "about 400"
- **What broke:** json.loads crashed on chatty/fenced replies; bad values saved silently.
- **Why:** We trusted model output like it was our own code.
- **Fix:** Prompt with rules + example, JSON mode, parse_book() validation, one retry with the error, then a human.
- **Tests:** 8 offline tests with fake_llm.py.
```

## Practice

**1. Improve a prompt.** Rewrite this prompt as a spec: *"Summarize this review."* The summary goes on a small card on the book page.

> [!example]- Answer to question 1
> For example: *"You write one-line summaries of book reviews for a small card on a library website. Rules: at most 20 words; say whether the reviewer liked the book; don't include names or personal details; if the text isn't a review, reply exactly `NOT_A_REVIEW`. Reply with the summary only."* It sets the role, the length, what to keep out, what to do in the odd case, and the format.

**2. What should `parse_book` do?** For each reply, say accept or reject: (a) `{"title": "Emma", "author": "Jane Austen", "genre": "romance", "pages": null}`, (b) the same with `"pages": -3`, (c) the same with an extra key `"rating": 5`.

> [!example]- Answer to question 2
> (a) **Accept**: null pages are allowed when the text doesn't say. (b) **Reject**: pages must be 1 to 5000. (c) **Reject**: wrong keys. Extra keys may look harmless, but rejecting them keeps the data predictable.

**3. Why only one retry?** Why not retry five times until it works?

> [!example]- Answer to question 3
> Each retry costs money and time, and the member or librarian is waiting. If the model fails twice on the same input, the input is usually the problem (like the recipe), so a person should look at it. One retry fixes most honest slips.

**4. Why a fake model?** Give three reasons the tests use `FakeLLM` and not the real API.

> [!example]- Answer to question 4
> They are **fast** (milliseconds), **free** (no tokens), and **repeatable** (the same result every run, so a failure means your code broke). They also work offline and in CI ([[49 Continuous Integration and Delivery]]), with no secret key.

**5. Roadmap exercise.** Add a rule to `parse_book`: the author must contain a space ("First Last"). Write a test for it first, then make it pass.

> [!example]- Answer to question 5
> Test: `parse_book(GOOD.replace("Bram Stoker", "Stoker"))` should raise `BadBook`. Code: add `if " " not in book["author"].strip(): raise BadBook("author must be 'First Last'")`. Run `pytest`: 9 passed.

## Can You Do This?

- [ ] Write a prompt with a role, rules, a format and an example
- [ ] Use JSON mode, and say what it does not guarantee
- [ ] Validate model output like user input
- [ ] Retry once with the error message, then hand over to a human
- [ ] Inject the model as a parameter so tests can use a fake
- [ ] Explain the difference between a test and an eval

## Summary

> [!success] Remember
> - A **prompt is a spec**: role, rules, format, one example.
> - **JSON mode** gives you JSON. It does not give you **correct** JSON.
> - **Model output is untrusted input.** Find it, validate it, every field.
> - **Retry once** with the error. Then a **human** decides.
> - **Inject** the model, so tests can use a **fake**: fast, free, repeatable.

**Next:** [[74 LLM Calls in Production]]: what to do when the AI service is slow, busy or down.
