---
title: Pagebound - Season 3
tags: [ai-engineering, story, setup]
aliases: [Season 3, Pagebound Season 3, Season 3 Starter, Season 3 Map]
---

# Pagebound - Season 3

← [[AI Engineering - Start Here|Home]] · **Next:** [[69 How Machines Learn]] →

> [!abstract] What this page is
> The story continues, with AI. Set up the Season 3 folder once here, in about 15 minutes: the data, a tiny AI client, and your free key. After that, every note starts with a real incident.

## The Story

Pagebound now serves four libraries. The code is clean (Phase 4 saw to that), it's fast, and you can see inside it. Now the requests change:

- *"Stop emailing reminders to people who are never late."*
- *"Show books like the one I just loved."*
- *"Search for 'a scary book set on the sea', not just titles."*
- *"Let members ask a librarian at midnight."*

Each one needs a part that **learns** or **talks**, and doesn't always give the same answer. Your job in Season 3 is to add those parts **without** losing what made Pagebound trustworthy: tests, safety, speed and a known cost.

![[ai-track-map.svg]]

## Set Up Your Season 3 Folder

### 1. Make the folder

```bash
mkdir pagebound-ai
cd pagebound-ai
git init
python -m pip install scikit-learn pytest
```

Create the files below in that folder. Open each callout to copy its code.

> [!example]- seed_ai.py (makes the loan data)
> %% embed _tools/ai_labs/starter/seed_ai.py %%
> ```python
> """Make the Season 3 data files. Usage: python seed_ai.py
>
> loans.csv      2,000 past loans (last year), with the answer: was it late?
> new_loans.csv    500 loans from this month, also with the answer
> The numbers are made up, but follow a hidden pattern, like real life does.
> """
> import csv, math, random
>
> random.seed(42)
>
> def make_loan():
>     pages = random.randint(100, 900)
>     past_late = min(5, int(random.expovariate(1.2)))  # most members: 0 or 1
>     days_allowed = random.choice([14, 21])
>     exam_season = 1 if random.random() < 0.25 else 0
>     # The hidden pattern. The model never sees this formula, only examples.
>     score = (-3.0 + 0.008 * (pages - 300) + 1.3 * past_late
>              + 1.6 * exam_season - 0.15 * (days_allowed - 14))
>     late = 1 if random.random() < 1 / (1 + math.exp(-score)) else 0
>     return [pages, past_late, days_allowed, exam_season, late]
>
> def write(name, n):
>     with open(name, "w", newline="") as f:
>         w = csv.writer(f)
>         w.writerow(["pages", "past_late", "days_allowed", "exam_season", "late"])
>         for _ in range(n):
>             w.writerow(make_loan())
>     print(f"wrote {n} rows to {name}")
>
> write("loans.csv", 2000)
> write("new_loans.csv", 500)
> ```

> [!example]- books.csv (our 30 books, all old enough to be public domain)
> %% embed _tools/ai_labs/starter/books.csv %%
> ```text
> id,title,author,genre,copies,description
> 1,Pride and Prejudice,Jane Austen,romance,3,A sharp young woman and a proud rich man misjudge each other in English country society.
> 2,Emma,Jane Austen,romance,2,A clever matchmaker meddles in her neighbours' love lives and learns about her own heart.
> 3,Jane Eyre,Charlotte Bronte,romance,2,An orphan becomes a governess in a gloomy house that hides a terrible secret.
> 4,Wuthering Heights,Emily Bronte,romance,1,A wild love between two people on the Yorkshire moors turns into revenge across generations.
> 5,Frankenstein,Mary Shelley,horror,2,A young scientist builds a living creature and runs from what he has made.
> 6,Dracula,Bram Stoker,horror,2,Letters and diaries follow a group of friends hunting an ancient vampire from Transylvania.
> 7,The Strange Case of Dr Jekyll and Mr Hyde,Robert Louis Stevenson,horror,1,A respected doctor finds a potion that releases his cruel hidden self.
> 8,The Picture of Dorian Gray,Oscar Wilde,horror,1,A handsome young man stays young while his painted portrait shows every sin.
> 9,A Study in Scarlet,Arthur Conan Doyle,mystery,2,A detective and an army doctor meet and solve a London murder with careful reasoning.
> 10,The Hound of the Baskervilles,Arthur Conan Doyle,mystery,3,A detective investigates a giant ghostly dog said to haunt a family on the moors.
> 11,The Moonstone,Wilkie Collins,mystery,1,A sacred diamond vanishes from a country house and many narrators try to explain how.
> 12,The Mysterious Affair at Styles,Agatha Christie,mystery,2,A Belgian detective untangles a poisoning in an English country house.
> 13,The Time Machine,H. G. Wells,science fiction,2,An inventor travels far into the future and finds humanity split into two strange races.
> 14,The War of the Worlds,H. G. Wells,science fiction,2,Martians land in England and their machines overwhelm every army.
> 15,Twenty Thousand Leagues Under the Seas,Jules Verne,science fiction,1,A professor is held aboard a secret submarine exploring the deep ocean.
> 16,Journey to the Centre of the Earth,Jules Verne,science fiction,1,A professor and his nephew climb down a volcano into a hidden world underground.
> 17,Treasure Island,Robert Louis Stevenson,adventure,3,A boy sails with pirates in search of buried gold and learns whom to trust.
> 18,The Count of Monte Cristo,Alexandre Dumas,adventure,1,A sailor wrongly jailed escapes finds a fortune and plans careful revenge.
> 19,Around the World in Eighty Days,Jules Verne,adventure,2,A precise English gentleman bets he can circle the globe in eighty days.
> 20,The Call of the Wild,Jack London,adventure,2,A pet dog is stolen and sold into the harsh life of a sled team in the Yukon.
> 21,Moby-Dick,Herman Melville,adventure,1,A sea captain hunts the white whale that took his leg at any cost.
> 22,Alice's Adventures in Wonderland,Lewis Carroll,children,3,A girl falls down a rabbit hole into a world of nonsense riddles and odd creatures.
> 23,The Wonderful Wizard of Oz,L. Frank Baum,children,2,A Kansas girl and three new friends follow a yellow road to meet a wizard.
> 24,The Secret Garden,Frances Hodgson Burnett,children,2,A lonely girl finds a locked garden and brings it and a sick cousin back to life.
> 25,Peter Pan,J. M. Barrie,children,2,A boy who will not grow up takes three children to an island of pirates and fairies.
> 26,Little Women,Louisa May Alcott,classic,2,Four sisters grow up during hard times and follow very different dreams.
> 27,Great Expectations,Charles Dickens,classic,2,A poor orphan gets money from a secret helper and learns what really matters.
> 28,A Tale of Two Cities,Charles Dickens,classic,1,Lives in London and Paris become tangled during the French Revolution.
> 29,The Adventures of Tom Sawyer,Mark Twain,classic,2,A mischievous boy on the Mississippi river finds trouble treasure and a murder.
> 30,Meditations,Marcus Aurelius,philosophy,1,A Roman emperor's private notes on calm duty and living well.
> ```

> [!example]- policies.md (the library handbook, used from note 76)
> %% embed _tools/ai_labs/starter/policies.md %%
> ```markdown
> # Pagebound Library Handbook
>
> ## Membership
>
> Membership is free for anyone who lives, works or studies in the city. Bring a photo ID and a proof of address to any desk. Children under 12 need a parent or guardian to sign up with them. A membership card lasts three years and is renewed free of charge.
>
> ## Borrowing
>
> Members can borrow up to 8 items at a time. Children's cards can hold up to 5 items. Most books can be kept for 14 days. Books marked "short loan" can be kept for 7 days. During exam weeks, students may borrow 2 extra items.
>
> ## Renewals
>
> You can renew a loan up to 2 times, online or at the desk, if nobody else has reserved the item. Each renewal adds 14 days from the day you renew. You cannot renew an item that is already overdue by more than 30 days.
>
> ## Late fees
>
> Late fees are 20 cents per day for each overdue item. The most you will be charged for one item is 5 dollars. Children's items have no late fees. Members with more than 10 dollars of unpaid fees cannot borrow until they pay.
>
> ## Lost or damaged items
>
> If you lose an item, tell us as soon as possible. You pay the replacement price shown in the catalog plus a 3 dollar processing fee. If you find the item within 60 days, we refund the replacement price but not the processing fee. Damaged items are charged in the same way.
>
> ## Reservations
>
> You can reserve up to 5 items that are on loan. We email you when an item is ready. Reserved items are held at the desk for 7 days, then go to the next person in line. Reservations are free.
>
> ## Opening hours
>
> The main branch is open Monday to Friday from 9:00 to 20:00, and Saturday from 10:00 to 17:00. It is closed on Sundays and public holidays. The book return box outside is open all the time; items returned there count as returned the next opening day.
>
> ## Digital services
>
> Members can use the free Wi-Fi, the public computers for up to 2 hours a day, and the online catalog. E-books and audiobooks can be borrowed for 21 days and return themselves automatically, so they never get late fees.
>
> ## Privacy
>
> We keep a record of what you borrow only while the item is on loan, plus 30 days for fees. After that, the link between you and the item is deleted. We never share or sell your borrowing history. Staff will not tell anyone what another member has borrowed.
>
> ## Events and rooms
>
> Reading clubs meet every second Thursday at 18:00. Study rooms can be booked for up to 3 hours a day, up to one week ahead, at the desk or online. Booking a room is free for members.
> ```

> [!example]- llm.py (a tiny AI client, standard library only)
> %% embed _tools/ai_labs/starter/llm.py %%
> ```python
> """A tiny client for any OpenAI-compatible AI API. Standard library only.
>
> Set these environment variables first (see Pagebound - Season 3):
>   LLM_API_KEY   your free key
>   LLM_BASE_URL  default: Google Gemini's OpenAI-compatible endpoint
>   LLM_MODEL     default: gemini-2.5-flash
>   EMBED_MODEL   default: gemini-embedding-001
> """
> import json, os, pathlib, time, urllib.error, urllib.request
>
> # Optional: read KEY=value lines from a .env file next to this one.
> # Never commit .env: add it to .gitignore.
> _env = pathlib.Path(__file__).with_name(".env")
> if _env.exists():
>     for line in _env.read_text().splitlines():
>         if "=" in line and not line.lstrip().startswith("#"):
>             k, v = line.split("=", 1)
>             os.environ.setdefault(k.strip(), v.strip())
>
> BASE_URL = os.environ.get(
>     "LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
> MODEL = os.environ.get("LLM_MODEL", "gemini-2.5-flash")
> EMBED_MODEL = os.environ.get("EMBED_MODEL", "gemini-embedding-001")
>
>
> class LLMError(Exception):
>     pass
>
>
> def _post(path, body, timeout=60):
>     key = os.environ.get("LLM_API_KEY")
>     if not key:
>         raise LLMError("LLM_API_KEY is not set. See Pagebound - Season 3.")
>     req = urllib.request.Request(
>         BASE_URL.rstrip("/") + path,
>         data=json.dumps(body).encode(),
>         headers={"Content-Type": "application/json",
>                  "Authorization": f"Bearer {key}"})
>     try:
>         with urllib.request.urlopen(req, timeout=timeout) as resp:
>             return json.loads(resp.read())
>     except urllib.error.HTTPError as e:
>         raise LLMError(f"HTTP {e.code}: {e.read().decode()[:300]}") from None
>     except (TimeoutError, urllib.error.URLError) as e:
>         raise LLMError(f"network problem or timeout: {e}") from None
>
>
> def chat(messages, temperature=1.0, max_tokens=None, json_mode=False, timeout=60):
>     """Send a list of {"role": ..., "content": ...} messages.
>     json_mode=True asks the API to reply with a JSON object (note 73).
>     Returns {"text": ..., "in_tokens": ..., "out_tokens": ..., "ms": ...}."""
>     if isinstance(messages, str):
>         messages = [{"role": "user", "content": messages}]
>     body = {"model": MODEL, "messages": messages, "temperature": temperature}
>     if max_tokens:
>         body["max_tokens"] = max_tokens
>     if json_mode:
>         body["response_format"] = {"type": "json_object"}
>     start = time.perf_counter()
>     data = _post("/chat/completions", body, timeout=timeout)
>     ms = round((time.perf_counter() - start) * 1000)
>     usage = data.get("usage", {})
>     return {"text": data["choices"][0]["message"]["content"] or "",
>             "in_tokens": usage.get("prompt_tokens"),
>             "out_tokens": usage.get("completion_tokens"),
>             "ms": ms}
>
>
> def embed(texts):
>     """Turn a list of texts into a list of vectors (lists of numbers)."""
>     data = _post("/embeddings", {"model": EMBED_MODEL, "input": list(texts)})
>     return [item["embedding"] for item in data["data"]]
> ```

> [!example]- fake_llm.py (a fake model for offline tests, used from note 73)
> %% embed _tools/ai_labs/starter/fake_llm.py %%
> ```python
> """A fake LLM for tests and offline labs: a test double, like in note 47.
>
> It has the same chat() shape as llm.py, but it never calls the network.
>   FakeLLM(replies=[...])      returns these replies in order (then repeats the last)
>   FakeLLM(reply_fn=f)         calls f(messages) to decide the reply
>   fail_rate, slow_rate        sometimes raise HTTP 429/503, or take 30 s
> Time is simulated: fake.clock adds up how long calls "took", without sleeping.
> """
> import random
> from llm import LLMError
>
>
> class FakeTimeout(LLMError):
>     pass
>
>
> class FakeLLM:
>     def __init__(self, replies=None, reply_fn=None, fail_rate=0.0, slow_rate=0.0,
>                  seed=0, ms=800):
>         self.replies, self.reply_fn = list(replies or ["OK"]), reply_fn
>         self.fail_rate, self.slow_rate, self.ms = fail_rate, slow_rate, ms
>         self.rng = random.Random(seed)
>         self.calls, self.clock = 0, 0.0
>
>     def chat(self, messages, temperature=1.0, max_tokens=None, json_mode=False,
>              timeout=60):
>         if isinstance(messages, str):
>             messages = [{"role": "user", "content": messages}]
>         self.calls += 1
>         roll = self.rng.random()
>         if roll < self.fail_rate:
>             self.clock += 0.2
>             raise LLMError(self.rng.choice(["HTTP 429: rate limit", "HTTP 503: overloaded"]))
>         took = 30.0 if roll < self.fail_rate + self.slow_rate else self.ms / 1000
>         if took > timeout:
>             self.clock += timeout
>             raise FakeTimeout(f"timed out after {timeout} s")
>         self.clock += took
>         if self.reply_fn:
>             text = self.reply_fn(messages)
>         else:
>             text = self.replies[min(self.calls - 1, len(self.replies) - 1)]
>         words = sum(len(m["content"].split()) for m in messages)
>         return {"text": text, "in_tokens": round(words * 1.3),
>                 "out_tokens": round(len(text.split()) * 1.3), "ms": round(took * 1000)}
> ```

> [!example]- check_llm.py (checks your key)
> %% embed _tools/ai_labs/starter/check_llm.py %%
> ```python
> """Check that your free AI key works. Usage: python check_llm.py"""
> import llm
>
> try:
>     reply = llm.chat("Reply with exactly: Pagebound is online.", temperature=0)
> except llm.LLMError as e:
>     print("Not working yet:", e)
>     raise SystemExit(1)
> print("Model:", llm.MODEL)
> print("Reply:", reply["text"].strip())
> print(f"Tokens in: {reply['in_tokens']}, out: {reply['out_tokens']}, "
>       f"time: {reply['ms']} ms")
> ```

Then make the data:

```text
$ python seed_ai.py
wrote 2000 rows to loans.csv
wrote 500 rows to new_loans.csv
```

> [!tip] Why `llm.py` uses only the standard library
> It sends one HTTPS `POST` with JSON, and reads JSON back. That's exactly what you did in [[32 HTTP and HTTPS]] and [[44 API Design]]. No magic: an AI API is just an API. Most AI providers offer the same "OpenAI-compatible" shape, so this one file works with all of them.

### 2. Get a free AI key

Part 1 (notes 69 to 71) needs **no key**. Get one before note 72.

| Provider | Free tier is good for | Get a key | Settings for `.env` |
|---|---|---|---|
| **Google AI Studio** (default) | chat **and** embeddings | [aistudio.google.com](https://aistudio.google.com/) → *Get API key* | only `LLM_API_KEY` |
| **Groq** | very fast chat | [console.groq.com](https://console.groq.com/) → *API Keys* | `LLM_BASE_URL=https://api.groq.com/openai/v1`, `LLM_MODEL=llama-3.1-8b-instant` |
| **OpenRouter** | many free models | [openrouter.ai](https://openrouter.ai/) → *Keys* | `LLM_BASE_URL=https://openrouter.ai/api/v1`, a model ending in `:free` |

Free tiers change often, and they limit how many requests you can send per minute. If one stops working, try another: only `.env` changes.

### 3. Keep the key secret

Create two files. The first holds your key. The second makes sure Git never sees it.

```text
# .env
LLM_API_KEY=paste-your-key-here
```

```text
# .gitignore
.env
__pycache__/
```

> [!warning] Check before your first commit
> Run `git status`. If `.env` appears in the list, stop: your `.gitignore` is wrong. A key pushed to GitHub is found by bots within minutes. If that happens, **delete the key** on the provider's site and make a new one. See [[45 Security Fundamentals]].

### 4. Check it works

```text
$ python check_llm.py
<!-- OUTPUT: check_llm -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

If you see `Not working yet: LLM_API_KEY is not set`, the `.env` file is missing or in the wrong folder. If you see `HTTP 400` or `HTTP 401`, the key is wrong. `HTTP 429` means "too many requests": wait a minute.

```bash
git add .
git commit -m "Season 3 starter"
```

## Your Incident Log

Keep one file, `INCIDENTS.md`, and add an entry after each note, as in Season 2. Here's the first one, from [[69 How Machines Learn]]:

```markdown
## 69 - Reminders went to everyone
- **What broke:** 2,000 reminder emails a month; on-time members unsubscribed.
- **Why:** We had no way to tell likely-late loans from the rest.
- **Fix:** A depth-3 decision tree trained on 1,600 past loans.
```

**Next:** [[69 How Machines Learn]] →
