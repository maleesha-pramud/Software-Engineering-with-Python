"""Lab 2: replay the same day with tracing on. Usage: python trace_day.py [--fixed]"""
import sys
import app
from day import run_day
from sim_model import SimModel
from tracing import traced

V35 = {"models": {"librarian": "big", "summary": "small", "agent": "big"},
       "history_turns": 3,         # fix 2: keep the last 3 turns, not the whole chat
       "cache_summaries": True,    # fix 1: summarize again only when a review arrives
       "max_tokens": 200}          # fix 3: cap answer length

if __name__ == "__main__":
    settings = V35 if "--fixed" in sys.argv else app.V34
    with open("calls.jsonl", "w") as log:
        run_day(settings, traced(SimModel().chat, log))
    print("wrote calls.jsonl with", "v3.5" if settings is V35 else "v3.4", "settings")
