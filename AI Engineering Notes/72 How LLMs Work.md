---
title: How LLMs Work
tags: [ai-engineering, llm, part-2]
aliases: [How LLMs Work, Large Language Models, Tokens, Context Window, Temperature, Hallucination, LLM Basics]
---

# How LLMs Work

← 71 Embeddings and Similarity (coming after the pilot) · [[AI Engineering - Start Here|Home]] · **Next:** 73 Prompts and Structured Output (coming after the pilot) → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Explain what a **large language model (LLM)** really does: predict the next **token**, again and again. You'll see why it gives different answers, why it forgets you, and why it confidently invents facts. Then you'll build Pagebound's first **Ask the Librarian** that keeps a conversation and only talks about books you really own.

> [!bug] Incident Card · Pagebound Season 3
> **Tuesday, 10:00.** A teammate shows a demo: a chat box on the home page, connected to an AI model. *"Members can ask it anything about books!"*
>
> You try it. You ask how many copies of *Dracula* Pagebound has. It says *"We have 4 copies, and 2 are available."* We have 2 copies, and the bot has never seen our database. You ask the same thing again and get a different answer. You tell it your name, and one message later it has forgotten.
>
> **Your job:** find out *why* it behaves like this, then fix all three problems before members see it.

## Lab 1 - Break It

*About 15 minutes.* You need the Season 3 folder and a free AI key, set up in [[Pagebound - Season 3]]. First, check that the key works:

```text
$ python check_llm.py
<!-- OUTPUT: check_llm -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

Now run three small experiments. Each one shows a different surprise.

> [!example]- break_it.py (new)
> %% embed _tools/ai_labs/72/break_it.py %%
> ```python
> """Lab 1: three surprises from a real LLM. Usage: python break_it.py"""
> import llm
>
> print("--- Surprise 1: same question, different answers")
> for i in range(3):
>     r = llm.chat("In one short sentence, recommend a classic mystery novel.",
>                  temperature=1.0)
>     print(f"try {i + 1}: {r['text'].strip()}")
>
> print("\n--- Surprise 2: it forgets you between calls")
> llm.chat("Hi! My name is Nimal and my favourite genre is horror.")
> r = llm.chat("What is my name and favourite genre?", temperature=0)
> print(r["text"].strip())
>
> print("\n--- Surprise 3: it answers about OUR library without knowing it")
> r = llm.chat("Is 'Dracula' available to borrow at Pagebound library right now, "
>              "and how many copies do we have? Answer in two sentences.",
>              temperature=0)
> print(r["text"].strip())
> ```

```text
$ python break_it.py
<!-- OUTPUT: break_it -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

> [!bug] Three problems
> 1. **Different answers** to the same question.
> 2. **No memory.** It forgot Nimal one call later.
> 3. **It doesn't know our library.** At best it admits that. At worst it makes up a number.
>
> Your exact words will differ from the ones above. That is surprise 1 again.

## The Big Idea

### An LLM predicts the next token

An LLM is a model, like the tree in [[69 How Machines Learn]], but enormous. It was trained on a huge amount of public text with one job: **given some text, guess what comes next**. To write an answer, it guesses one piece, adds it to the text, and guesses again.

![[ai-next-token.svg]]

That's the whole trick. It doesn't look facts up. It produces text that is **likely**, given what it saw in training.

### See it with a toy model

You can build a tiny version yourself, with no AI key. This toy only knows which word followed which in our 30 book descriptions.

> [!example]- tiny_lm.py (new)
> %% embed _tools/ai_labs/72/tiny_lm.py %%
> ```python
> """A toy language model: it only knows which word tends to follow which.
> Usage: python tiny_lm.py [temperature]      (no API key needed)"""
> import csv, random, sys
> from collections import Counter, defaultdict
>
> temperature = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
>
> # 1. "Training": read every book description and count word pairs.
> follows = defaultdict(Counter)
> for book in csv.DictReader(open("books.csv")):
>     words = ["<start>"] + book["description"].lower().rstrip(".").split() + ["<end>"]
>     for a, b in zip(words, words[1:]):
>         follows[a][b] += 1
>
> print("After 'a', the model has seen:", follows["a"].most_common(5))
>
> # 2. "Generating": pick the next word again and again.
> def next_word(word):
>     options = follows[word]
>     if temperature == 0:                       # always the top choice
>         return options.most_common(1)[0][0]
>     weights = [n ** (1 / temperature) for n in options.values()]
>     return random.choices(list(options), weights)[0]
>
> for attempt in range(3):
>     word, out = "<start>", []
>     while len(out) < 15:
>         word = next_word(word)
>         if word == "<end>":
>             break
>         out.append(word)
>     print(f"temperature {temperature}, try {attempt + 1}:", " ".join(out))
> ```

```text
$ python tiny_lm.py 0
After 'a', the model has seen: [('detective', 2), ('professor', 2), ('secret', 2), ('boy', 2), ('sharp', 1)]
temperature 0.0, try 1: a detective and a detective and a detective and a detective and a detective and
temperature 0.0, try 2: a detective and a detective and a detective and a detective and a detective and
temperature 0.0, try 3: a detective and a detective and a detective and a detective and a detective and

$ python tiny_lm.py 1
After 'a', the model has seen: [('detective', 2), ('professor', 2), ('secret', 2), ('boy', 2), ('sharp', 1)]
temperature 1.0, try 1: a sharp young while his painted portrait shows every sin
temperature 1.0, try 2: a kansas girl and fairies
temperature 1.0, try 3: martians land in english country house
```

Look closely. Two big lessons are hiding here:

- **Temperature 0** always takes the top word, so all three tries are the same (and stuck in a loop). **Temperature 1** picks by chance, so every try is different. Run it yourself: your sentences won't match these.
- *"Martians land in english country house"* sounds like a real sentence, but no such book exists. The toy glued together pieces it had seen. Real LLMs do this too, far more convincingly. It's called **hallucination**: fluent text that isn't true.

A real LLM is this idea scaled up hugely. It looks at the whole text so far, not only the last word. But the core loop is the same.

### Temperature

![[ai-temperature.svg]]

**Temperature** controls how bold the pick is. At 0, the top token wins every time (as steady as the model can be). Higher values flatten the chances, so less likely tokens get picked more often. Use **0 for facts, data and code**, and higher values for ideas and stories.

### Tokens and the context window

Models don't read letters or whole words. They read **tokens**: common chunks of text. In English, one token is about 4 letters.

![[ai-tokens.svg]]

Two facts make tokens matter to an engineer:

- **You pay per token**, for what you send *and* what comes back. More tokens is also slower.
- The **context window** is the most tokens a model can handle in one call: your instructions, any data, the chat so far, *and* the answer. Anything outside the window, the model simply can't see.

### No memory between calls

An LLM API is **stateless**, like the HTTP requests in [[32 HTTP and HTTPS]]: each call stands alone. The "memory" in chat apps is an illusion. The app keeps a list of messages and sends the **whole list** every time.

![[ai-stateless.svg]]

Messages have **roles**. `system` sets the rules ("You are Pagebound's librarian"). `user` is the person. `assistant` is the model's earlier replies.

### It doesn't know your data

The model learned from public text, up to some date. It has never seen Pagebound's database. So when you ask about *your* copies, it can only guess. The fix is to **give it the facts in the message** and tell it to use only those.

## Lab 2 - Fix It

*About 15 minutes.* Three fixes, one for each problem:

1. **Memory:** keep a `history` list, and send all of it each time.
2. **Steady answers:** use `temperature=0`.
3. **Real facts:** put our catalog in the `system` message, with a rule to use only that.

> [!example]- librarian.py (new)
> %% embed _tools/ai_labs/72/librarian.py %%
> ```python
> """Lab 2: a first Ask the Librarian. Usage: python librarian.py"""
> import csv
> import llm
>
> books = list(csv.DictReader(open("books.csv")))
> catalog = "\n".join(f"- {b['title']} by {b['author']} ({b['genre']}), "
>                     f"copies: {b['copies']}" for b in books)
>
> SYSTEM = f"""You are the librarian of Pagebound, a small library.
> Only recommend books from this catalog. If a book is not in it, say so.
> Keep answers to two sentences.
>
> Catalog:
> {catalog}"""
>
> history = [{"role": "system", "content": SYSTEM}]   # fix 1: we keep the memory
>
> def ask(question):
>     history.append({"role": "user", "content": question})
>     r = llm.chat(history, temperature=0)            # fix 2: steady answers
>     history.append({"role": "assistant", "content": r["text"]})
>     print(f"You: {question}\nLibrarian: {r['text'].strip()}")
>     print(f"   [{r['in_tokens']} tokens in, {r['out_tokens']} out, {r['ms']} ms]\n")
>
> ask("Hi! My name is Nimal and my favourite genre is horror.")
> ask("What is my name? Suggest one book for me.")
> ask("How many copies of Dracula do you have?")
> ask("Do you have The Hunger Games?")
> ```

```text
$ python librarian.py
<!-- OUTPUT: librarian -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

> [!success] All three problems fixed
> It remembers Nimal, it gives the real number of copies of *Dracula*, and it says no to a book we don't own.

Now look at the numbers in square brackets. **Tokens in grows with every turn**, because we resend the whole history each time. That's the price of memory. In note 80 you'll track this cost, just as you tracked latency in [[59 Observability]].

> [!warning] This fix won't scale
> Our catalog has 30 books, so it fits in the system message. A real library has 30,000. That won't fit in the window, and you'd pay for all of it on every message. Part 3 fixes this: **search** for the few books that matter, and send only those. That's called **RAG** (notes 75-76).

> [!info]- Using a different free provider
> `llm.py` works with any **OpenAI-compatible** API. Change three lines in your `.env`:
> ```text
> LLM_BASE_URL=https://api.groq.com/openai/v1
> LLM_MODEL=llama-3.1-8b-instant
> LLM_API_KEY=your-groq-key
> ```
> OpenRouter also offers free models: use `https://openrouter.ai/api/v1` and a model name that ends in `:free`. Free tiers have **rate limits** (requests per minute). If you see `HTTP 429`, wait a minute. Note 74 shows how code should handle that.

```bash
git add .
git commit -m "Ask the Librarian: history, temperature 0, catalog in system prompt"
```

```markdown
## 72 - The chatbot made up our stock
- **What broke:** The demo bot invented copy counts, changed answers, and forgot users.
- **Why:** An LLM predicts likely text; it has no memory between calls and has never seen our data.
- **Fix:** Send the full history, use temperature 0, put the catalog in the system message.
- **Limit:** Only works while the catalog is small. Tokens grow every turn.
```

## Practice

**1. Explain it to a friend.** In two sentences, without the word "intelligent", explain what an LLM does when it answers.

> [!example]- Answer to question 1
> It looks at the text so far and predicts the most likely next piece (token), adds it, and repeats until the answer is done. It learned what "likely" means from a huge amount of training text.

**2. Pick the temperature.** What temperature would you use for: (a) turning a member's message into JSON for the database, (b) writing five fun names for a reading club, (c) answering "is this book available"?

> [!example]- Answer to question 2
> (a) **0**: you want the same, exact format every time. (b) **About 0.8 to 1.0**: you want variety. (c) **0**, and the facts must come from your database, not the model.

**3. Count the cost.** A chat sends a 1,000-token system message, and each turn adds about 100 tokens. Roughly how many input tokens does turn 10 send? Why does that matter?

> [!example]- Answer to question 3
> About 1,000 + 10 × 100 = **2,000 tokens** (counting both questions and replies in the history). Every turn costs more than the last, and very long chats can hit the context window. Real apps trim or summarize old messages.

**4. Spot the hallucination risk.** A member asks the bot: *"What's the late fee for a book that's 3 days late?"* Our system message doesn't mention fees. What will probably happen, and how do you fix it?

> [!example]- Answer to question 4
> The model will probably **invent** a plausible fee, because it predicts likely text. Fix: put the real fee rules in the message, or tell it to say "please ask at the desk" when the answer isn't in what you gave it. Even better, compute the fee in normal code ([[69 How Machines Learn|not everything needs a model]]).

**5. Roadmap exercise.** In `librarian.py`, change `temperature=0` to `temperature=1.5` and run it twice. What changes, and does it still follow the catalog rule?

> [!example]- Answer to question 5
> The wording changes between runs, and sometimes it gets wordier or odder. Usually it still follows the catalog rule, because the facts are in the message. But higher temperature makes rare mistakes more likely. For a library assistant, steady is better.

## Can You Do This?

- [ ] Explain "next-token prediction" with a picture
- [ ] Say what temperature does, and choose one for a task
- [ ] Explain tokens, and why they cost money and time
- [ ] Explain the context window
- [ ] Keep a chat history so a model "remembers"
- [ ] Explain hallucination, and reduce it by giving the model the facts

## Summary

> [!success] Remember
> - An LLM **predicts the next token**, again and again. It produces *likely* text, not checked facts.
> - **Temperature 0** for facts and code. Higher for ideas.
> - You pay per **token**, in and out. Everything must fit in the **context window**.
> - The API has **no memory**. Your code sends the whole history.
> - The model doesn't know **your** data. Give it the facts, and tell it to use only those.

**Next:** 73 Prompts and Structured Output (after the pilot): get answers your code can trust, as JSON.
