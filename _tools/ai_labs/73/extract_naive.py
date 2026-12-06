"""Lab 1, step 1: the prototype. A librarian pastes a messy blurb; we want a row."""
import json
import llm

BLURB = """NEW ARRIVAL!!! dracula - stoker, bram (1897). Our copy: 418 pp, paperback.
Spooky Victorian vampire tale told through letters & diary entries. Great for October!"""

reply = llm.chat(f"Get the title, author, genre and pages from this text as JSON:\n{BLURB}")
print("Model said:\n" + reply["text"])
book = json.loads(reply["text"])          # the prototype trusts it completely
print("Saved:", book)
