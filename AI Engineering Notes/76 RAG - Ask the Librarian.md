---
title: RAG - Ask the Librarian
tags: [ai-engineering, rag, llm, part-3]
aliases: [RAG, Retrieval-Augmented Generation, Ask the Librarian, Chunking, Citations, Grounding]
---

# RAG - Ask the Librarian

← [[75 Vector Search]] · [[AI Engineering - Start Here|Home]] · **Next:** [[77 Evals]] → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Build **RAG** (retrieval-augmented generation): find the right parts of your own documents, put them in the prompt as numbered sources, and make the model answer **only** from them, with citations, or say "I don't know". You'll also see why **how you cut** documents into chunks decides whether the answer can be found at all.

> [!bug] Incident Card · Pagebound Season 3
> **Friday, 16:00.** Members ask Ask the Librarian about the rules: fees, renewals, lost books. It answers confidently. A member is told late fees are *"usually around 10 to 25 cents a day"*. Another is told she *can't* get a refund for a lost book she found. Both are wrong for Pagebound, and the second one cost us a complaint.
>
> The rules are all written in the **library handbook**. The model has never read it.
>
> **Your job:** make the librarian answer from the handbook, show where each answer came from, and admit when the handbook doesn't say.

## Lab 1 - Break It

*About 15 minutes.* Copy `policies.md` (the handbook) from [[Pagebound - Season 3]] into your folder.

### Step 1: ask with no sources

> [!example]- rag_naive.py (new)
> %% embed _tools/ai_labs/76/rag_naive.py %%
> ```python
> """Lab 1, step 1: ask the model about OUR rules, with no sources."""
> import llm
>
> for q in ["What is the late fee per day at Pagebound library?",
>           "If I find a book I lost and already paid for, do I get my money back?"]:
>     r = llm.chat(q + " Answer in one sentence.", temperature=0)
>     print(f"Q: {q}\nA: {r['text'].strip()}\n")
> ```

```text
$ python rag_naive.py
<!-- OUTPUT: rag_naive -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

The model gives typical library answers, not ours. That's hallucination again, from [[72 How LLMs Work]]: likely text, not our facts.

### Step 2: find the right part

We'll give the model the right part of the handbook. First we must **find** it. Documents are cut into **chunks** (pieces small enough to search and to fit in a prompt), and each chunk becomes a vector. This script cuts the handbook two ways, then asks which chunk best matches two questions. It uses TF-IDF from note 71, so it runs offline.

> [!example]- retriever.py (new)
> %% embed _tools/ai_labs/76/retriever.py %%
> ```python
> """Split documents into chunks, turn chunks into vectors, find the best ones.
> Works offline with TF-IDF; pass embed=llm.embed to use an AI embedding model."""
> import re
> import numpy as np
> from sklearn.feature_extraction.text import TfidfVectorizer
>
>
> def chunk_fixed(text, size=200):
>     """Cut every `size` characters, wherever that lands."""
>     text = re.sub(r"\s+", " ", text)
>     return [text[i:i + size] for i in range(0, len(text), size)]
>
>
> def chunk_sections(text):
>     """One chunk per '## ' section, with its heading kept as context."""
>     parts = re.split(r"\n## ", text)
>     return [("## " + p if i else p).strip() for i, p in enumerate(parts) if p.strip()][1:]
>
>
> class Retriever:
>     def __init__(self, chunks, embed=None):
>         self.chunks, self.embed = chunks, embed
>         if embed:
>             v = np.array(embed(chunks))
>             self.vecs = v / np.linalg.norm(v, axis=1, keepdims=True)
>         else:
>             self.tfidf = TfidfVectorizer(stop_words="english")
>             self.vecs = self.tfidf.fit_transform(chunks)
>
>     def search(self, question, k=3):
>         if self.embed:
>             q = np.array(self.embed([question])[0])
>             scores = self.vecs @ (q / np.linalg.norm(q))
>         else:
>             scores = (self.vecs @ self.tfidf.transform([question]).T).toarray().ravel()
>         best = np.argsort(-scores)[:k]
>         return [(self.chunks[i], float(scores[i])) for i in best]
> ```

> [!example]- chunking.py (new)
> %% embed _tools/ai_labs/76/chunking.py %%
> ```python
> """Lab 1, step 2: does the best chunk contain the answer? Two ways to cut."""
> from retriever import Retriever, chunk_fixed, chunk_sections
>
> text = open("policies.md").read()
> print(f"Handbook: {len(text.split())} words, about {round(len(text.split()) * 1.3)} tokens\n")
>
> for name, chunks in [("fixed 200 characters", chunk_fixed(text)),
>                      ("one chunk per section", chunk_sections(text))]:
>     r = Retriever(chunks)
>     print(f"--- {name}: {len(chunks)} chunks")
>     for question in ["How much is the late fee per day?",
>                      "Can I get my money back if I find a lost book?"]:
>         best, score = r.search(question, k=1)[0]
>         print(f"Q: {question}\n   best chunk ({score:.2f}): {best[:150]!r}")
>     print()
> ```

```text
$ python chunking.py
Handbook: 478 words, about 621 tokens

--- fixed 200 characters: 13 chunks
Q: How much is the late fee per day?
   best chunk (0.28): 'he desk, if nobody else has reserved the item. Each renewal adds 14 days from the day you renew. You cannot renew an item that is already overdue by m'
Q: Can I get my money back if I find a lost book?
   best chunk (0.16): ' pay. ## Lost or damaged items If you lose an item, tell us as soon as possible. You pay the replacement price shown in the catalog plus a 3 dollar pr'

--- one chunk per section: 10 chunks
Q: How much is the late fee per day?
   best chunk (0.33): "## Late fees\n\nLate fees are 20 cents per day for each overdue item. The most you will be charged for one item is 5 dollars. Children's items have no l"
Q: Can I get my money back if I find a lost book?
   best chunk (0.12): '## Lost or damaged items\n\nIf you lose an item, tell us as soon as possible. You pay the replacement price shown in the catalog plus a 3 dollar process'
```

> [!bug] Bad cuts hide the answer
> With 200-character chunks, the late-fee question finds a chunk about **renewals**, and the lost-book chunk stops at "a 3 dollar pr", **before** the refund rule. If the model only sees that chunk, it will say "no refund": exactly the complaint from the Incident Card.

## The Big Idea

### Retrieve, Augment, Generate

**RAG** is three steps. It's the most common way to make an LLM answer about **your** data:

![[ai-rag-pipeline.svg]]

1. **Retrieve:** search your chunks for the few that best match the question (note 75's vector search, or TF-IDF).
2. **Augment:** put them in the prompt as numbered **sources**, with rules: use only these, cite them, say "I don't know" otherwise.
3. **Generate:** the model writes the answer from the sources.

This **grounds** the answer in your text. When the handbook changes, you re-index it. There's no retraining. And every answer can show its sources, so a person can check it.

> [!tip] Why not paste the whole handbook?
> Our handbook is only about 621 tokens, so for Pagebound alone you could. But real libraries have many handbooks, FAQs, the catalog and the event calendar: millions of tokens. That won't fit in the window, and you'd pay for all of it on every question (note 72). RAG sends only the 3 chunks that matter.

### Chunking

![[ai-chunking.svg]]

Cut on **meaning**, not on character counts: by section, by heading or by paragraph. Keep the heading with the text, because it tells the search (and the model) what the chunk is about. For long sections, use some **overlap** between chunks, so a rule cut in two still appears whole in one of them.

### Trust, but verify

The model can still invent things, or cite a source it was never given. So the code checks: every `[n]` must point at a real source. If not, we reply "I don't know" instead. It's the same habit as validating JSON in [[73 Prompts and Structured Output]].

## Lab 2 - Fix It

*About 20 minutes.* Section chunks, top 3 sources, strict rules, and a citation check.

> [!example]- rag.py (new)
> %% embed _tools/ai_labs/76/rag.py %%
> ```python
> """Lab 2: Ask the Librarian with RAG: Retrieve, Augment the prompt, Generate.
> Usage: python rag.py          (real model)
>        python rag.py --show   (offline: print the prompt that would be sent)"""
> import re, sys
> import llm
> from retriever import Retriever, chunk_sections
>
> SYSTEM = """You are the librarian of Pagebound. Answer the member's question using ONLY
> the numbered sources below. After each fact, cite its source like [1].
> If the sources don't contain the answer, reply exactly:
> "I don't know. Please ask at the desk."
> Keep answers to two sentences."""
>
> retriever = Retriever(chunk_sections(open("policies.md").read()))
>
>
> def build_messages(question, k=3):
>     found = retriever.search(question, k)
>     sources = "\n\n".join(f"[{i}] {text}" for i, (text, _) in enumerate(found, 1))
>     return [{"role": "system", "content": SYSTEM + "\n\nSources:\n" + sources},
>             {"role": "user", "content": question}], found
>
>
> def bad_citations(answer, n_sources):
>     """Citations that point at a source we never gave: a sign of invention."""
>     return [int(c) for c in re.findall(r"\[(\d+)\]", answer)
>             if not 1 <= int(c) <= n_sources]
>
>
> def ask(question, chat=llm.chat):
>     messages, found = build_messages(question)
>     text = chat(messages, temperature=0)["text"].strip()
>     if bad_citations(text, len(found)):
>         return "I don't know. Please ask at the desk."
>     return text
>
>
> QUESTIONS = ["How much is the late fee per day?",
>              "If I find a book I lost, do I get my money back?",
>              "Can my 10-year-old get her own card?",
>              "Do you sell coffee?"]
>
> if __name__ == "__main__":
>     if "--show" in sys.argv:
>         messages, _ = build_messages(QUESTIONS[0])
>         for m in messages:
>             print(f"--- {m['role']} ---\n{m['content']}\n")
>     else:
>         for q in QUESTIONS:
>             print(f"Q: {q}\nA: {ask(q)}\n")
> ```

First, look at exactly what the model will receive. `--show` builds the prompt and prints it, with no key needed:

```text
$ python rag.py --show
--- system ---
You are the librarian of Pagebound. Answer the member's question using ONLY
the numbered sources below. After each fact, cite its source like [1].
If the sources don't contain the answer, reply exactly:
"I don't know. Please ask at the desk."
Keep answers to two sentences.

Sources:
[1] ## Late fees

Late fees are 20 cents per day for each overdue item. The most you will be charged for one item is 5 dollars. Children's items have no late fees. Members with more than 10 dollars of unpaid fees cannot borrow until they pay.

[2] ## Lost or damaged items

If you lose an item, tell us as soon as possible. You pay the replacement price shown in the catalog plus a 3 dollar processing fee. If you find the item within 60 days, we refund the replacement price but not the processing fee. Damaged items are charged in the same way.

[3] ## Digital services

Members can use the free Wi-Fi, the public computers for up to 2 hours a day, and the online catalog. E-books and audiobooks can be borrowed for 21 days and return themselves automatically, so they never get late fees.

--- user ---
How much is the late fee per day?
```

The answer is right there in source [1]. Now ask the real model four questions, including one the handbook can't answer:

```text
$ python rag.py
<!-- OUTPUT: rag -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

Test the plumbing offline, with the fake model:

> [!example]- test_rag.py (new)
> %% embed _tools/ai_labs/76/test_rag.py %%
> ```python
> """Offline tests for the RAG plumbing. Usage: python -m pytest -q test_rag.py"""
> from fake_llm import FakeLLM
> from rag import ask, bad_citations, build_messages
>
>
> def test_right_section_is_retrieved_first():
>     _, found = build_messages("How much is the late fee per day?")
>     assert found[0][0].startswith("## Late fees")
>
>
> def test_prompt_contains_numbered_sources():
>     messages, _ = build_messages("When are you open on Saturday?")
>     assert "[1] ## Opening hours" in messages[0]["content"]
>
>
> def test_citation_to_missing_source_is_caught():
>     assert bad_citations("Fees are 20 cents [1], max 5 dollars [7].", 3) == [7]
>
>
> def test_invented_citation_becomes_dont_know():
>     fake = FakeLLM(replies=["Coffee costs 2 dollars [9]."])
>     assert ask("Do you sell coffee?", chat=fake.chat).startswith("I don't know")
>
>
> def test_good_answer_passes_through():
>     fake = FakeLLM(replies=["Late fees are 20 cents per day [1]."])
>     assert ask("late fee?", chat=fake.chat) == "Late fees are 20 cents per day [1]."
> ```

```text
$ python -m pytest -v test_rag.py
test_rag.py::test_right_section_is_retrieved_first PASSED                [ 20%]
test_rag.py::test_prompt_contains_numbered_sources PASSED                [ 40%]
test_rag.py::test_citation_to_missing_source_is_caught PASSED            [ 60%]
test_rag.py::test_invented_citation_becomes_dont_know PASSED             [ 80%]
test_rag.py::test_good_answer_passes_through PASSED                      [100%]
============================== 5 passed in 1.07s ==============================
```

> [!success] Grounded, cited, and honest
> Answers now come from the handbook, each one cites its section, and questions the handbook can't answer get "I don't know".

> [!info]- Switch to AI embeddings for retrieval
> TF-IDF works here because members' questions share words with the handbook. For questions in other words ("Can my kid sign up alone?"), use the embedding model from note 75: `Retriever(chunks, embed=llm.embed)`. Note 77 shows how to **measure** which one retrieves better, instead of guessing.

```bash
git add .
git commit -m "Ask the Librarian with RAG: section chunks, top-3 sources, citation check"
```

```markdown
## 76 - The librarian made up our rules
- **What broke:** Wrong late fee, wrong "no refund" answer.
- **Why:** The model never saw our handbook; 200-character chunks also cut rules in half.
- **Fix:** RAG: section chunks, top 3 sources in the prompt, answer only from sources with [n] citations, check citations, else "I don't know".
```

## Practice

**1. Name the steps.** A member asks "Can I renew online?". Describe what happens in each of the three RAG steps.

> [!example]- Answer to question 1
> **Retrieve:** search the chunks; the "Renewals" section comes out on top. **Augment:** put the top 3 chunks into the prompt as [1] [2] [3], with the rules. **Generate:** the model answers, for example *"Yes, you can renew online up to 2 times if nobody has reserved it [1]."*

**2. Fix the chunking.** A 3-page section about "Fees and fines" is too long for one chunk. How would you cut it?

> [!example]- Answer to question 2
> Cut it by paragraph or by sub-heading, and put the section heading ("Fees and fines") at the top of **each** chunk so it stays findable. Add a small overlap (for example, one sentence) between neighbours, so a rule that spans a boundary appears whole somewhere.

**3. Why "I don't know"?** Why is "I don't know. Please ask at the desk." a good answer and not a failure?

> [!example]- Answer to question 3
> A wrong answer about rules or money harms members and trust, as the Incident Card showed. "I don't know" sends them to a person, who can help. A good assistant knows the edge of its knowledge.

**4. Stale index.** The library changes the late fee to 25 cents. What must happen in the RAG system, and what happens if nobody does it?

> [!example]- Answer to question 4
> Update `policies.md` and **re-index**: re-chunk it, and re-embed the changed chunks. If nobody does, the librarian keeps citing the old 20 cents, with a confident citation. Automate it: re-index whenever the document changes (for example, in the deploy pipeline from [[49 Continuous Integration and Delivery]]).

**5. Roadmap exercise.** Run `python rag.py --show` after changing `k=3` to `k=1` in `build_messages`. Ask "Can e-books be late?". Which source does it send, and is that enough?

> [!example]- Answer to question 5
> Note 77 finds that this question's top-1 chunk is **Late fees**, not **Digital services**, where the real answer is. With k=1 the model never sees the right section, and would likely answer wrongly from the late-fee rules. With k=3, Digital services is included. That's why we send 3 sources.

## Can You Do This?

- [ ] Explain RAG's three steps with a picture
- [ ] Chunk a document by meaning, keeping headings
- [ ] Write a prompt that forces sources, citations and "I don't know"
- [ ] Check citations in code
- [ ] Test RAG plumbing offline with a fake model
- [ ] Explain why the index must be rebuilt when documents change

## Summary

> [!success] Remember
> - **RAG** = Retrieve your chunks, Augment the prompt, Generate the answer.
> - It **grounds** answers in your text, with no retraining. Update docs, re-index.
> - **Chunk on meaning**, keep headings. Bad cuts hide answers.
> - Demand **citations** and **"I don't know"**. Check the citations in code.
> - Send a few sources (k = 3), not one: the best match isn't always first.

**Next:** [[77 Evals]]: measure how often the librarian is right, before members find out.
