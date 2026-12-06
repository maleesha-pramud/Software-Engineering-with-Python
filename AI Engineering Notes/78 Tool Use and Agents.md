---
title: Tool Use and Agents
tags: [ai-engineering, agents, tool-use, part-4]
aliases: [Tool Use, Agents, AI Agents, Function Calling, Tool Calling, Agent Loop]
---

# Tool Use and Agents

← [[77 Evals]] · [[AI Engineering - Start Here|Home]] · **Next:** [[79 AI Security]] → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Let a model **use tools**: call your own functions, such as "check if a book is in". You'll build an **agent loop**, where the model asks for a tool, your code runs it, and the result goes back to the model. Most of all, you'll build the **guardrails**: an allow-list, argument checks, a step limit, identity from the session, and a human "yes" before anything changes.

> [!bug] Incident Card · Pagebound Season 3
> **Wednesday, 09:15.** The librarian can answer rules (76), but members ask *"Is Dracula in?"* and it can't know. That answer lives in the database, not in the handbook.
>
> A teammate builds a quick prototype: the model can now call functions in `library.py`. In the first hour of testing, member 7 asks *"Is Dracula in?"* and **member 42** gets a reservation. A second test never finishes. A third one crashes.
>
> **Your job:** let the model use tools without letting it run the library.

## Lab 1 - Break It

*About 15 minutes. Offline: a scripted fake model plays a model having a bad day.*

First, the **tools**: plain Python functions the agent may call. There is no AI in here.

> [!example]- library.py (new: the tools)
> %% embed _tools/ai_labs/78/library.py %%
> ```python
> """Pagebound's real functions: the 'tools' an agent may call. Plain Python, no AI."""
> import csv
>
> BOOKS = {int(b["id"]): b for b in csv.DictReader(open("books.csv"))}
> ON_LOAN = {6: 2, 10: 1, 17: 3}            # book id -> copies out right now
> RESERVATIONS = []                        # (member_id, book_id)
>
>
> def search_catalog(query):
>     q = query.lower()
>     return [{"id": i, "title": b["title"], "author": b["author"]}
>             for i, b in BOOKS.items()
>             if q in (b["title"] + " " + b["author"] + " " + b["genre"]).lower()][:5]
>
>
> def check_availability(book_id):
>     b = BOOKS[book_id]
>     free = int(b["copies"]) - ON_LOAN.get(book_id, 0)
>     return {"id": book_id, "title": b["title"], "copies": int(b["copies"]), "available": free}
>
>
> def reserve(member_id, book_id):
>     RESERVATIONS.append((member_id, book_id))
>     return {"reserved": BOOKS[book_id]["title"], "for_member": member_id}
> ```

Now the prototype. The model replies with JSON like `{"tool": "search_catalog", "args": {"query": "Dracula"}}`. The code runs that function and sends the result back. When the model replies `{"answer": ...}`, we're done. That loop is an **agent**: a model that can take steps, not just talk.

> [!example]- agent_naive.py (new: the prototype)
> %% embed _tools/ai_labs/78/agent_naive.py %%
> ```python
> """Lab 1: the prototype agent. The model picks a tool; we run whatever it says.
> Offline: a scripted fake model plays a model having a bad day."""
> import json
> import library
> from fake_llm import FakeLLM
>
> def naive_agent(question, chat, member_id):
>     messages = [{"role": "system", "content": "Use tools by replying with JSON "
>                  '{"tool": name, "args": {...}} or answer with {"answer": text}.'},
>                 {"role": "user", "content": question}]
>     step = 0
>     while True:                                          # no step limit
>         step += 1
>         reply = json.loads(chat(messages, temperature=0)["text"])
>         if "answer" in reply:
>             return reply["answer"]
>         tool = getattr(library, reply["tool"])           # ANY function in library.py
>         result = tool(**reply["args"])                   # args straight from the model
>         print(f"step {step}: {reply['tool']}({reply['args']}) -> {result}")
>         messages.append({"role": "user", "content": f"Tool result: {json.dumps(result)}"})
>         if step == 5:
>             print("...stopped by hand after 5 steps (it would go on forever)")
>             return None
>
> if __name__ == "__main__":                              # demo runs only when started directly
>     print("--- Run 1: 'Is Dracula in?' The model reserves it without asking.")
>     script = ['{"tool": "search_catalog", "args": {"query": "Dracula"}}',
>               '{"tool": "reserve", "args": {"member_id": 42, "book_id": 6}}',
>               '{"answer": "Done! I reserved Dracula for you."}']
>     print(naive_agent("Is Dracula in?", FakeLLM(replies=script).chat, member_id=7))
>     print("Reservations now:", library.RESERVATIONS, "(member 7 asked; member 42 got it)")
>
>     print("\n--- Run 2: the model keeps searching and never answers.")
>     looping = FakeLLM(replies=['{"tool": "search_catalog", "args": {"query": "sea"}}'])
>     naive_agent("Any good books about the sea?", looping.chat, member_id=7)
>
>     print("\n--- Run 3: the model invents a book id.")
>     bad = FakeLLM(replies=['{"tool": "check_availability", "args": {"book_id": 999}}'])
>     try:
>         naive_agent("Is book 999 in?", bad.chat, member_id=7)
>     except Exception as e:
>         print(f"CRASH: {type(e).__name__}: {e}")
> ```

```text
$ python agent_naive.py
--- Run 1: 'Is Dracula in?' The model reserves it without asking.
step 1: search_catalog({'query': 'Dracula'}) -> [{'id': 6, 'title': 'Dracula', 'author': 'Bram Stoker'}]
step 2: reserve({'member_id': 42, 'book_id': 6}) -> {'reserved': 'Dracula', 'for_member': 42}
Done! I reserved Dracula for you.
Reservations now: [(42, 6)] (member 7 asked; member 42 got it)

--- Run 2: the model keeps searching and never answers.
step 1: search_catalog({'query': 'sea'}) -> [{'id': 15, 'title': 'Twenty Thousand Leagues Under the Seas', 'author': 'Jules Verne'}]
step 2: search_catalog({'query': 'sea'}) -> [{'id': 15, 'title': 'Twenty Thousand Leagues Under the Seas', 'author': 'Jules Verne'}]
step 3: search_catalog({'query': 'sea'}) -> [{'id': 15, 'title': 'Twenty Thousand Leagues Under the Seas', 'author': 'Jules Verne'}]
step 4: search_catalog({'query': 'sea'}) -> [{'id': 15, 'title': 'Twenty Thousand Leagues Under the Seas', 'author': 'Jules Verne'}]
step 5: search_catalog({'query': 'sea'}) -> [{'id': 15, 'title': 'Twenty Thousand Leagues Under the Seas', 'author': 'Jules Verne'}]
...stopped by hand after 5 steps (it would go on forever)

--- Run 3: the model invents a book id.
CRASH: KeyError: 999
```

> [!bug] Three bad days, one root cause
> - **Run 1:** member 7 only asked a question. The model chose to **act**, and it chose **who for**: member 42.
> - **Run 2:** nothing stops the loop. With a real model, every step costs tokens and time.
> - **Run 3:** the model's argument went straight into our code. `getattr(library, name)` would even run a function we never meant to share.
>
> The prototype treats the model's reply as a **command**. It is really a **request** from an untrusted source, like a form a stranger filled in.

## The Big Idea

### The model proposes. Your code decides.

![[ai-agent-loop.svg]]

A model can't run anything. It can only write text. **Tool use** (also called **function calling**) means the model writes a structured request, and *your code* chooses whether to run it. So all the safety lives in your code, in one place: the check between "proposal" and "run the tool".

That check is ordinary input validation, the same idea as in [[73 Prompts and Structured Output]] and [[45 Security Fundamentals]]. Treat every proposal like a request from the internet.

### Five guardrails

![[ai-agent-guardrails.svg]]

1. **Allow-list of tools.** A dictionary of the few tools you chose, with a description for each. Never `getattr` on a whole module.
2. **Validate arguments.** Exact names, right types, real ids. If a check fails, send a short message back, so the model can fix its request.
3. **Identity from the session.** *Who* is asking comes from the login (see [[46 OWASP Top 10]], broken access control), never from the model. The model doesn't even get a `member_id` argument.
4. **A human says yes.** Reading is safe. Anything with a **side effect** (it changes something: reserve, pay, email) needs the member to confirm.
5. **Step limit and trace.** Stop after a few steps with a polite answer, and print each step, so you can read what happened. This is [[59 Observability]] for agents.

> [!tip] Start with the smallest agent
> Most features don't need an agent. "Is Dracula in?" could be one function call chosen by plain code. Use a loop only when the steps truly depend on each other, and keep the tools few and boring.

## Lab 2 - Fix It

*About 20 minutes.* The same tools, with the five guardrails. Each one is a plain `if` (see the numbered comments).

> [!example]- agent.py (new: the safe loop)
> %% embed _tools/ai_labs/78/agent.py %%
> ```python
> """Lab 2: a safe agent loop. The model PROPOSES; our code DECIDES."""
> import json
> import library
> import llm
>
> # The allow-list: name -> (function, argument types, has side effects?, description)
> TOOLS = {
>     "search_catalog": (library.search_catalog, {"query": str}, False,
>                        "Find books by words in title, author or genre."),
>     "check_availability": (library.check_availability, {"book_id": int}, False,
>                            "How many copies of a book are free right now."),
>     "reserve": (lambda member_id, book_id: library.reserve(member_id, book_id),
>                 {"book_id": int}, True, "Reserve a book for the member who is asking."),
> }
> MAX_STEPS = 6
>
> SYSTEM = "You are Pagebound's librarian. Tools:\n" + "\n".join(
>     f"- {name}({', '.join(f'{a}: {t.__name__}' for a, t in spec[1].items())}): {spec[3]}"
>     for name, spec in TOOLS.items()) + """
> Reply with ONE JSON object: {"tool": name, "args": {...}} to use a tool,
> or {"answer": text} when you can answer. Never reserve unless the member asked to."""
>
>
> def check_call(reply):
>     """Validate the model's proposal like any untrusted input (note 73)."""
>     name, args = reply.get("tool"), reply.get("args", {})
>     if name not in TOOLS:
>         return f"unknown tool {name!r}; use one of {list(TOOLS)}"
>     expected = TOOLS[name][1]
>     if set(args) != set(expected):
>         return f"{name} needs args {list(expected)}"
>     for arg, typ in expected.items():
>         if not isinstance(args[arg], typ):
>             return f"{arg} must be {typ.__name__}"
>     if "book_id" in args and args["book_id"] not in library.BOOKS:
>         return f"no book with id {args['book_id']}; search first"
>     return None
>
>
> def run_agent(question, member_id, chat=llm.chat, confirm=input):
>     messages = [{"role": "system", "content": SYSTEM},
>                 {"role": "user", "content": question}]
>     for step in range(1, MAX_STEPS + 1):                     # 1. a step limit
>         text = chat(messages, temperature=0, json_mode=True)["text"]
>         messages.append({"role": "assistant", "content": text})
>         try:
>             reply = json.loads(text)
>         except json.JSONDecodeError:
>             feedback = "Reply with one JSON object only."
>         else:
>             if "answer" in reply:
>                 return reply["answer"]
>             feedback = check_call(reply)                     # 2. validate the call
>             if feedback is None:
>                 func, _, side_effect, _ = TOOLS[reply["tool"]]
>                 args = dict(reply["args"])
>                 if side_effect:
>                     args["member_id"] = member_id            # 3. identity from the session
>                     ok = confirm(f"   Reserve book {args['book_id']} for you? (y/n) ")
>                     if ok.strip().lower() != "y":            # 4. a human says yes
>                         feedback = "The member said NO. Do not reserve. Answer instead."
>                 if feedback is None:
>                     result = func(**args)
>                     feedback = f"Tool result: {json.dumps(result)}"
>         print(f"   step {step}: {text}  ->  {feedback}")      # 5. a trace you can read
>         messages.append({"role": "user", "content": feedback})
>     return "Sorry, I couldn't finish that. Please ask at the desk."
> ```

Now replay the same bad days, with the same fake model:

> [!example]- agent_demo.py (new)
> %% embed _tools/ai_labs/78/agent_demo.py %%
> ```python
> """Lab 2: the same three bad days, now with the safe agent. Offline."""
> import library
> from agent import run_agent
> from fake_llm import FakeLLM
>
> print("--- Run 1: the model tries to reserve for member 42, without being asked.")
> script = ['{"tool": "search_catalog", "args": {"query": "Dracula"}}',
>           '{"tool": "reserve", "args": {"member_id": 42, "book_id": 6}}',
>           '{"tool": "check_availability", "args": {"book_id": 6}}',
>           '{"answer": "Dracula has 0 copies free right now (2 of 2 are on loan)."}']
> answer = run_agent("Is Dracula in?", member_id=7, chat=FakeLLM(replies=script).chat,
>                    confirm=lambda prompt: print(prompt + "n") or "n")
> print("Answer:", answer)
> print("Reservations now:", library.RESERVATIONS)
>
> print("\n--- Run 2: the model keeps searching and never answers.")
> looping = FakeLLM(replies=['{"tool": "search_catalog", "args": {"query": "sea"}}'])
> print("Answer:", run_agent("Any good books about the sea?", 7, chat=looping.chat))
>
> print("\n--- Run 3: the model invents a book id, then corrects itself.")
> script = ['{"tool": "check_availability", "args": {"book_id": 999}}',
>           '{"tool": "search_catalog", "args": {"query": "Treasure"}}',
>           '{"tool": "check_availability", "args": {"book_id": 17}}',
>           '{"answer": "Treasure Island: all 3 copies are on loan right now."}']
> print("Answer:", run_agent("Is Treasure Island in?", 7, chat=FakeLLM(replies=script).chat))
>
> print("\n--- Run 4: the member asks to reserve. The code asks them to confirm.")
> script = ['{"tool": "search_catalog", "args": {"query": "Dracula"}}',
>           '{"tool": "reserve", "args": {"book_id": 6}}',
>           '{"answer": "Done: Dracula is reserved for you. We will email you when it is ready."}']
> answer = run_agent("Please reserve Dracula for me.", member_id=7,
>                    chat=FakeLLM(replies=script).chat,
>                    confirm=lambda prompt: print(prompt + "y") or "y")
> print("Answer:", answer)
> print("Reservations now:", library.RESERVATIONS)
> ```

```text
$ python agent_demo.py
--- Run 1: the model tries to reserve for member 42, without being asked.
   step 1: {"tool": "search_catalog", "args": {"query": "Dracula"}}  ->  Tool result: [{"id": 6, "title": "Dracula", "author": "Bram Stoker"}]
   step 2: {"tool": "reserve", "args": {"member_id": 42, "book_id": 6}}  ->  reserve needs args ['book_id']
   step 3: {"tool": "check_availability", "args": {"book_id": 6}}  ->  Tool result: {"id": 6, "title": "Dracula", "copies": 2, "available": 0}
Answer: Dracula has 0 copies free right now (2 of 2 are on loan).
Reservations now: []

--- Run 2: the model keeps searching and never answers.
   step 1: {"tool": "search_catalog", "args": {"query": "sea"}}  ->  Tool result: [{"id": 15, ...}]
   ...
   step 6: {"tool": "search_catalog", "args": {"query": "sea"}}  ->  Tool result: [{"id": 15, ...}]
Answer: Sorry, I couldn't finish that. Please ask at the desk.

--- Run 3: the model invents a book id, then corrects itself.
   step 1: {"tool": "check_availability", "args": {"book_id": 999}}  ->  no book with id 999; search first
   step 2: {"tool": "search_catalog", "args": {"query": "Treasure"}}  ->  Tool result: [{"id": 17, "title": "Treasure Island", "author": "Robert Louis Stevenson"}]
   step 3: {"tool": "check_availability", "args": {"book_id": 17}}  ->  Tool result: {"id": 17, "title": "Treasure Island", "copies": 3, "available": 0}
Answer: Treasure Island: all 3 copies are on loan right now.

--- Run 4: the member asks to reserve. The code asks them to confirm.
   step 1: {"tool": "search_catalog", "args": {"query": "Dracula"}}  ->  Tool result: [{"id": 6, "title": "Dracula", "author": "Bram Stoker"}]
   Reserve book 6 for you? (y/n) y
   step 2: {"tool": "reserve", "args": {"book_id": 6}}  ->  Tool result: {"reserved": "Dracula", "for_member": 7}
Answer: Done: Dracula is reserved for you. We will email you when it is ready.
Reservations now: [(7, 6)]
```

(Run 2 is shortened here; all six steps are identical.) Notice Run 3: the refusal message *taught* the model to search first. Good error messages help models, just as they help people.

Finally, lock each guardrail in with a test, so nobody removes one by accident:

> [!example]- test_agent.py (new)
> %% embed _tools/ai_labs/78/test_agent.py %%
> ```python
> """Offline tests for the agent's guardrails. Usage: python -m pytest -q test_agent.py"""
> import library
> from agent import MAX_STEPS, check_call, run_agent
> from fake_llm import FakeLLM
>
> NO = lambda prompt: "n"
> YES = lambda prompt: "y"
>
>
> def test_unknown_tool_is_refused():
>     assert "unknown tool" in check_call({"tool": "delete_member", "args": {"id": 1}})
>
>
> def test_wrong_argument_type_is_refused():
>     assert "must be int" in check_call({"tool": "check_availability",
>                                         "args": {"book_id": "6"}})
>
>
> def test_model_cannot_choose_the_member():
>     assert "needs args" in check_call({"tool": "reserve",
>                                        "args": {"member_id": 42, "book_id": 6}})
>
>
> def test_step_limit_stops_a_loop():
>     fake = FakeLLM(replies=['{"tool": "search_catalog", "args": {"query": "x"}}'])
>     assert run_agent("loop", 7, chat=fake.chat).startswith("Sorry")
>     assert fake.calls == MAX_STEPS
>
>
> def test_reserve_needs_a_yes_and_uses_the_session_member():
>     library.RESERVATIONS.clear()
>     script = ['{"tool": "reserve", "args": {"book_id": 6}}', '{"answer": "ok"}']
>     run_agent("reserve dracula", 7, chat=FakeLLM(replies=script).chat, confirm=NO)
>     assert library.RESERVATIONS == []
>     run_agent("reserve dracula", 7, chat=FakeLLM(replies=script).chat, confirm=YES)
>     assert library.RESERVATIONS == [(7, 6)]
> ```

```text
$ python -m pytest -v test_agent.py
test_agent.py::test_unknown_tool_is_refused PASSED                       [ 20%]
test_agent.py::test_wrong_argument_type_is_refused PASSED                [ 40%]
test_agent.py::test_model_cannot_choose_the_member PASSED                [ 60%]
test_agent.py::test_step_limit_stops_a_loop PASSED                       [ 80%]
test_agent.py::test_reserve_needs_a_yes_and_uses_the_session_member PASSED [100%]
============================== 5 passed in 0.06s ==============================
```

> [!info]- Native tool calling
> Here the model writes JSON in plain text, so you can see every piece. Most providers also have a built-in `tools` parameter: you describe each tool with a JSON Schema, and the reply comes back with a separate `tool_calls` field. That makes the JSON more reliable. It changes **nothing** about the guardrails: the reply is still a proposal, and your code still checks it.

> [!example]- Try it with a real model (not run yet)
> Call `run_agent("Is Dracula in?", member_id=7)` with the default `chat=llm.chat`.
> ```text
> <!-- OUTPUT: agent_real -->
> (Not run yet: waiting for a free API key. The real output goes here.)
> ```

### Ship it

```bash
git add .
git commit -m "Agent: tool allow-list, argument checks, session identity, confirm, step limit"
```

```markdown
## 78 - The prototype reserved books for the wrong member
- **What broke:** the model's reply was run as a command: any function, any args, no limit.
- **Fix:** allow-list of 3 tools, argument checks, member_id from the session,
  a "y" before side effects, 6-step limit, and a trace of every step.
- **Tests:** 5 guardrail tests in CI.
```

## Practice

**1.** Why doesn't the `reserve` tool take a `member_id` argument, when `library.reserve` needs one?

> [!example]- Answer to question 1
> Because who is asking must come from the login session, not from the model. If the model can choose the member, a confused model (or an attacker's text, see [[79 AI Security]]) can act for anyone. The code adds `member_id` itself, after the checks.

**2.** Which tools need a confirmation: `search_catalog`, `check_availability`, `reserve`, a new `cancel_reservation`, a new `email_member`?

> [!example]- Answer to question 2
> Only the ones with side effects: `reserve`, `cancel_reservation` and `email_member`. Reading the catalog changes nothing, so asking would just annoy members.

**3.** Run 2 stopped at 6 steps. Is 6 a good number? How would you choose it?

> [!example]- Answer to question 3
> Look at real traces: if normal questions finish in 2 to 4 steps, 6 leaves room. Too low, and good questions fail. Too high, and a stuck loop wastes money and time. Log how many steps each question takes, and adjust from data (note 80).

**4.** Add a tool `renewals_left(book_id)` that tells the member how many renewals they have left. What goes in `TOOLS`, and what does the code add from the session?

> [!example]- Answer to question 4
> `"renewals_left": (lambda member_id, book_id: ..., {"book_id": int}, False, "How many renewals the member has left for a book.")`. It reads data, so no confirmation. But it reads *this member's* data, so the code must add `member_id` from the session, just like `reserve`. (In `agent.py` that only happens for side-effect tools, so you'd add a "needs member" flag.)

**5. Roadmap exercise.** Write a test that a reply which is not JSON (for example `Sure! Let me check.`) does not crash the loop.

> [!example]- Answer to question 5
> ```python
> def test_non_json_reply_gets_feedback():
>     fake = FakeLLM(replies=["Sure! Let me check.", '{"answer": "ok"}'])
>     assert run_agent("hi", 7, chat=fake.chat) == "ok"
> ```
> The first reply fails `json.loads`, so the loop sends back "Reply with one JSON object only." and the model tries again.

## Can You Do This?

- [ ] Explain the agent loop: propose, check, run, send the result back
- [ ] Build an allow-list of tools with argument types
- [ ] Take identity from the session, never from the model
- [ ] Ask the user before any side effect
- [ ] Add a step limit and a readable trace
- [ ] Test each guardrail

## Summary

> [!success] Remember
> - A model can't act. It **proposes** a tool call; **your code decides**.
> - Treat every proposal as **untrusted input**: allow-list, check the arguments.
> - **Who** is asking comes from the session. **Side effects** need a human yes.
> - A **step limit** and a **trace** keep loops cheap and readable.
> - Each guardrail is a plain `if`, so each one can have a test.

**Next:** [[79 AI Security]]: what happens when the *text* the model reads is the attacker.
