"""Lab 2, step 2: turn the log into answers. Which feature costs what? How slow?"""
import json
from collections import defaultdict


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(len(values) * p / 100))]


rows = [json.loads(line) for line in open("calls.jsonl")]
by = defaultdict(list)
for r in rows:
    by[r["feature"]].append(r)
total = sum(r["cost"] for r in rows)

print(f"{'feature':<10}{'calls':>7}{'tokens in':>12}{'$ / day':>9}{'share':>7}"
      f"{'p50 ms':>8}{'p95 ms':>8}")
for feature, rs in sorted(by.items(), key=lambda kv: -sum(r["cost"] for r in kv[1])):
    dollars = sum(r["cost"] for r in rs)
    ms = [r["ms"] for r in rs]
    print(f"{feature:<10}{len(rs):>7,}{sum(r['in_tokens'] for r in rs):>12,}{dollars:>9.2f}"
          f"{dollars / total:>7.0%}{pct(ms, 50):>8,}{pct(ms, 95):>8,}")
print(f"{'TOTAL':<10}{len(rows):>7,}{sum(r['in_tokens'] for r in rows):>12,}{total:>9.2f}"
      f"   -> ${total * 30:,.0f} a month")
