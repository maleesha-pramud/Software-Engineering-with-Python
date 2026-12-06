"""Pagebound's three AI features, as they shipped in v3.4. Each one calls chat()."""
import random

HANDBOOK = open("policies.md", encoding="utf-8").read().split("\n## ")[1:]

V34 = {"models": {"librarian": "big", "summary": "big", "agent": "big"},
       "history_turns": None,      # resend the whole chat every time
       "cache_summaries": False,   # summarize the reviews on every page view
       "max_tokens": None}         # no limit on answer length


def top_sections(question, k=3):
    words = set(question.lower().split())
    return sorted(HANDBOOK, key=lambda s: -len(words & set(s.lower().split())))[:k]


def librarian(question, history, chat, s):
    if s["history_turns"] is not None:
        history = history[-2 * s["history_turns"]:]        # keep only the last N turns
    sources = "\n\n".join(top_sections(question))
    messages = ([{"role": "system", "content": "Answer from these sources:\n" + sources}]
                + history + [{"role": "user", "content": question}])
    return chat(messages, model=s["models"]["librarian"], max_tokens=s["max_tokens"],
                words=70, feature="librarian")


def make_reviews(seed=1):
    rng, out = random.Random(seed), {}
    bits = ["I loved the characters", "the ending surprised me", "a slow start",
            "beautifully written", "too long in the middle", "my book club argued for hours",
            "I read it in one weekend", "the descriptions are wonderful"]
    for book in range(1, 31):
        out[book] = [f"{rng.choice(bits).capitalize()}, and {rng.choice(bits)}. "
                     f"{rng.choice(bits).capitalize()}." for _ in range(rng.randint(20, 60))]
    return out


SUMMARY_CACHE = {}


def summarize(book, reviews, chat, s):
    key = (book, len(reviews))                 # a new review changes the key
    if s["cache_summaries"] and key in SUMMARY_CACHE:
        return SUMMARY_CACHE[key]
    messages = [{"role": "system", "content": "Summarize what readers say in 2 sentences."},
                {"role": "user", "content": "\n".join(reviews)}]
    reply = chat(messages, model=s["models"]["summary"], max_tokens=s["max_tokens"],
                 words=40, feature="summary")
    SUMMARY_CACHE[key] = reply
    return reply


def agent(question, chat, s, steps=3):
    messages = [{"role": "system", "content": "You are Pagebound's librarian. Tools: "
                 "search_catalog, check_availability, reserve. " * 6},
                {"role": "user", "content": question}]
    for _ in range(steps):
        reply = chat(messages, model=s["models"]["agent"], max_tokens=s["max_tokens"],
                     words=25, feature="agent")
        messages += [{"role": "assistant", "content": reply["text"]},
                     {"role": "user", "content": "Tool result: " + "data " * 40}]
