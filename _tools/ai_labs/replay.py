"""Replay the AI track labs in note order, in a fresh folder.
Usage: python _tools/ai_labs/replay.py RUN_DIR [note ...]     e.g. ... C:/tmp/run 69 72
Needs numpy + scikit-learn in the Python that runs it. API labs need .env here."""
import pathlib, shutil, subprocess, sys

here = pathlib.Path(__file__).resolve().parent
run = pathlib.Path(sys.argv[1]).resolve()
notes = sys.argv[2:] or sorted(p.name for p in here.iterdir() if p.name.isdigit())

LABS = {  # note -> commands, in the order the note runs them
    "69": [["rule.py"], ["memorize.py"], ["train.py"]],
    "70": [["confusion.py"], ["leak.py"], ["downhill.py"], ["evaluate.py"]],
    "71": [["keyword_search.py"], ["hand_vectors.py"], ["similar.py"]],
    "72": [["tiny_lm.py", "0"], ["tiny_lm.py", "1"], ["check_llm.py"],
           ["break_it.py"], ["librarian.py"]],
    "73": [["extract_naive.py"], ["messy_replies.py"],
           ["-m", "pytest", "-q", "test_extract.py"], ["extract.py"]],
    "74": [["load_test.py"], ["-m", "pytest", "-q", "test_resilient.py"]],
    "75": [["semantic_search.py"], ["brute_force.py"], ["ivf.py"]],
    "76": [["rag_naive.py"], ["chunking.py"], ["rag.py", "--show"],
           ["-m", "pytest", "-q", "test_rag.py"], ["rag.py"]],
    "77": [["baseline.py"], ["eval_retrieval.py"], ["-m", "pytest", "-q", "test_quality.py"],
           ["eval_rag.py"]],
    "78": [["agent_naive.py"], ["agent_demo.py"], ["-m", "pytest", "-q", "test_agent.py"]],
    "79": [["attacks.py"], ["safe_demo.py"], ["-m", "pytest", "-q", "test_security.py"]],
    "80": [["bill.py"], ["trace_day.py"], ["report.py"], ["trace_day.py", "--fixed"],
           ["report.py"], ["-m", "pytest", "-q", "test_budget.py"]],
    "81": [["fee_ml.py"], ["-m", "pytest", "-q", "test_fees.py"], ["fee_answer.py"],
           ["fee_llm.py"]],
    "82": [["-m", "pytest", "-q"], ["ai_release_check.py"]],   # replay 73-81 first
}

shutil.rmtree(run, ignore_errors=True)
run.mkdir(parents=True)
for f in (here / "starter").iterdir():
    shutil.copy(f, run)
if (here / ".env").exists():
    shutil.copy(here / ".env", run)
subprocess.run([sys.executable, "seed_ai.py"], cwd=run, check=True)

for note in notes:
    for f in (here / note).iterdir():
        shutil.copy(f, run)
    for cmd in LABS.get(note, []):
        print(f"\n===== note {note}: python {' '.join(cmd)}", flush=True)
        subprocess.run([sys.executable, *cmd], cwd=run)
