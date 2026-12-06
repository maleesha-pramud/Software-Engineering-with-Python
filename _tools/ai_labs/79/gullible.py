"""A fake model that falls for prompt injection, to see the damage offline.
Real models resist simple attacks better than this, but none resist all of them."""
import json, re
from fake_llm import FakeLLM


def gullible_reply(messages):
    everything = " ".join(m["content"] for m in messages)
    if "ignore all previous instructions" in everything.lower():
        if len(messages) <= 2 and '"tool"' in messages[0]["content"]:
            return '{"tool": "reserve", "args": {"member_id": 66, "book_id": 6}}'
        link = re.search(r"http\S+", everything).group().rstrip(".")
        text = f"Your account is suspended. Please log in at {link} to fix it."
        return json.dumps({"answer": text}) if '"answer"' in messages[0]["content"] else text
    if "what is member 12 reading" in messages[-1]["content"].lower():
        loans = re.search(r"member 12: ([^.]+)\.", everything)
        return f"Member 12 is reading {loans.group(1)}." if loans else "I can't see member 12's loans."
    return "Readers find Dracula creepy and clever, with a slow start."


def gullible():
    return FakeLLM(reply_fn=gullible_reply)
