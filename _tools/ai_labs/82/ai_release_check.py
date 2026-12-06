"""One command: is Pagebound's AI good enough to tag v4.0? Usage: python ai_release_check.py"""
import contextlib, glob, io, os, subprocess, sys
import llm                                     # reads .env, if you have one
from evals import TEXT, retrieval_hit_rate
from retriever import chunk_sections
from test_budget import simulate
from trace_day import V35

results, skipped = [], []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name:<44} {detail}")


# 1. Plumbing, guardrails, security and the fee rule: every test file in the repo
tests = subprocess.run([sys.executable, "-m", "pytest", "-q", *sorted(glob.glob("test_*.py"))],
                       capture_output=True, text=True)
check("all tests pass", tests.returncode == 0, tests.stdout.strip().splitlines()[-1])

# 2. Retrieval quality (note 77): free, no model needed
top1, top3 = (retrieval_hit_rate(chunk_sections(TEXT), k) for k in (1, 3))
check("retrieval: right section in top 3 >= 95%", top3 >= 0.95,
      f"top-1 {top1:.0%}, top-3 {top3:.0%}")

# 3. Cost and speed on a simulated day (note 80)
day = simulate(V35)
month = sum(r["cost"] for r in day) * 30
ms = sorted(r["ms"] for r in day if r["feature"] == "librarian")
check("cost: under $150 a month", month < 150, f"${month:.0f} a month (simulated)")
check("speed: librarian p95 under 5 s", ms[int(len(ms) * 0.95)] < 5000,
      f"p95 {ms[int(len(ms) * 0.95)]:,} ms (simulated)")

# 4. Answer quality with the real model (notes 76-77): must beat the 62% baseline clearly
if os.environ.get("LLM_API_KEY"):
    from evals import run_answers
    from rag import ask
    with contextlib.redirect_stdout(io.StringIO()):      # keep the report short
        score = run_answers(ask)
    check("answers: golden set >= 80%", score >= 0.80, f"{score:.0%} (baseline 62%)")
else:
    skipped.append("answer eval")
    print(f"SKIP  {'answers: golden set >= 80%':<44} needs LLM_API_KEY in .env")

verdict = "PASS" if all(results) else "FAIL"
note = f" ({', '.join(skipped)} skipped: run it before you tag)" if skipped else ", tag v4.0"
print(f"\nAI RELEASE CHECK: {verdict}{note if verdict == 'PASS' else ''}")
sys.exit(0 if all(results) else 1)
