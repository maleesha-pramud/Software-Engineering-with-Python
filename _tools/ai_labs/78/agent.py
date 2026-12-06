"""Lab 2: a safe agent loop. The model PROPOSES; our code DECIDES."""
import json
import library
import llm

# The allow-list: name -> (function, argument types, has side effects?, description)
TOOLS = {
    "search_catalog": (library.search_catalog, {"query": str}, False,
                       "Find books by words in title, author or genre."),
    "check_availability": (library.check_availability, {"book_id": int}, False,
                           "How many copies of a book are free right now."),
    "reserve": (lambda member_id, book_id: library.reserve(member_id, book_id),
                {"book_id": int}, True, "Reserve a book for the member who is asking."),
}
MAX_STEPS = 6

SYSTEM = "You are Pagebound's librarian. Tools:\n" + "\n".join(
    f"- {name}({', '.join(f'{a}: {t.__name__}' for a, t in spec[1].items())}): {spec[3]}"
    for name, spec in TOOLS.items()) + """
Reply with ONE JSON object: {"tool": name, "args": {...}} to use a tool,
or {"answer": text} when you can answer. Never reserve unless the member asked to."""


def check_call(reply):
    """Validate the model's proposal like any untrusted input (note 73)."""
    name, args = reply.get("tool"), reply.get("args", {})
    if name not in TOOLS:
        return f"unknown tool {name!r}; use one of {list(TOOLS)}"
    expected = TOOLS[name][1]
    if set(args) != set(expected):
        return f"{name} needs args {list(expected)}"
    for arg, typ in expected.items():
        if not isinstance(args[arg], typ):
            return f"{arg} must be {typ.__name__}"
    if "book_id" in args and args["book_id"] not in library.BOOKS:
        return f"no book with id {args['book_id']}; search first"
    return None


def run_agent(question, member_id, chat=llm.chat, confirm=input):
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": question}]
    for step in range(1, MAX_STEPS + 1):                     # 1. a step limit
        text = chat(messages, temperature=0, json_mode=True)["text"]
        messages.append({"role": "assistant", "content": text})
        try:
            reply = json.loads(text)
        except json.JSONDecodeError:
            feedback = "Reply with one JSON object only."
        else:
            if "answer" in reply:
                return reply["answer"]
            feedback = check_call(reply)                     # 2. validate the call
            if feedback is None:
                func, _, side_effect, _ = TOOLS[reply["tool"]]
                args = dict(reply["args"])
                if side_effect:
                    args["member_id"] = member_id            # 3. identity from the session
                    ok = confirm(f"   Reserve book {args['book_id']} for you? (y/n) ")
                    if ok.strip().lower() != "y":            # 4. a human says yes
                        feedback = "The member said NO. Do not reserve. Answer instead."
                if feedback is None:
                    result = func(**args)
                    feedback = f"Tool result: {json.dumps(result)}"
        print(f"   step {step}: {text}  ->  {feedback}")      # 5. a trace you can read
        messages.append({"role": "user", "content": feedback})
    return "Sorry, I couldn't finish that. Please ask at the desk."
