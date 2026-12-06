"""Run the same checks as .github/workflows/ci.yml, on your laptop, before you push.
Usage: python ci_local.py [--skip docker]
"""
import importlib.util
import shutil
import subprocess
import sys

APP = ["store.py", "server.py", "auth.py", "loans.py", "notifiers.py", "policies.py",
       "audiobooks.py", "stats.py"]
STEPS = [
    ("tests", [sys.executable, "-m", "pytest", "-q"]),
    ("security", [sys.executable, "-m", "bandit", "-q", "-ll", *APP]),
    ("docker", ["docker", "build", "-q", "-t", "pagebound:ci", "."]),
]
skip = sys.argv[sys.argv.index("--skip") + 1:] if "--skip" in sys.argv else []


def why_skip(name):
    if name in skip:
        return "skipped with --skip (GitHub still runs it)"
    if name == "security" and importlib.util.find_spec("bandit") is None:
        return "bandit isn't installed: python -m pip install bandit"
    if name == "docker" and shutil.which("docker") is None:
        return "Docker isn't installed (GitHub still runs it)"
    return None


failed, skipped = False, 0
for name, command in STEPS:
    reason = why_skip(name)
    if reason:
        print(f"SKIP  {name:<10} {reason}")
        skipped += 1
        continue
    done = subprocess.run(command, capture_output=True, text=True)
    lines = (done.stdout + done.stderr).strip().splitlines() or ["(no output)"]
    print(f"{'PASS' if done.returncode == 0 else 'FAIL'}  {name:<10} {lines[-1][:70]}")
    failed = failed or done.returncode != 0

note = f" ({skipped} skipped: GitHub runs every step)" if skipped else ""
print("\nCI: FAIL, don't push this" if failed else f"\nCI: PASS{note}")
sys.exit(1 if failed else 0)
