"""Lab 1: run one day of v3.4 traffic. All we get is the provider's invoice."""
from day import run_day
from sim_model import SimModel, cost
import app

totals = {"calls": 0, "in": 0, "out": 0, "dollars": 0.0}
model = SimModel()


def chat(messages, **kw):
    r = model.chat(messages, **kw)
    totals["calls"] += 1
    totals["in"] += r["in_tokens"]
    totals["out"] += r["out_tokens"]
    totals["dollars"] += cost(r["model"], r["in_tokens"], r["out_tokens"])
    return r


run_day(app.V34, chat)
print("PROVIDER INVOICE (one day)")
print(f"  requests:      {totals['calls']:>12,}")
print(f"  input tokens:  {totals['in']:>12,}")
print(f"  output tokens: {totals['out']:>12,}")
print(f"  total:         ${totals['dollars']:>11,.2f}")
print(f"  x 30 days:     ${totals['dollars'] * 30:>11,.2f}   (budget was $150 a month)")
