"""Replay Phase 3's Pagebound labs in note order, in a clean folder.

Usage: python _tools/p3_labs/replay.py RUN_DIR [notes...]
Each note folder holds the files that note adds or changes (its final state).
A "<note>_break" folder, if present, is copied first: the files of Lab 1 (Break It).
Steps: ["run", args...] runs python; ["server", port?] starts server.py in the background;
["stop"] stops the servers this script started (only those); ["copy", folder] copies a folder in;
["rm", file] deletes a file from the run folder; ["file", folder, name] copies one file.
Needs pytest in the Python that runs it.
"""
import atexit, os, shutil, subprocess, sys, time
from pathlib import Path

here = Path(__file__).resolve().parent
run = Path(sys.argv[1]).resolve()
notes = sys.argv[2:] or sorted(p.name for p in here.iterdir() if p.name[:2].isdigit()
                               and "_" not in p.name)

ATTACKS = [["run", "tryit.py", "POST", "login", "name=admin' --", "password=anything"],
             ["run", "tryit.py", "GET", "search", "q=zzz' UNION SELECT id, password, 0 FROM users --"]]

LABS = {
    "35": [["run", "fines_float.py"], ["copy", "35"], ["run", "fines_demo.py"],
           ["run", "-m", "pytest", "-q", "test_fines.py"]],
    "36": [["copy", "36"], ["server"], ["run", "server.py"], ["run", "tryit.py", "GET", "health"],
           ["stop"]],
    "37": [["server"], ["run", "race_check.py"], ["stop"], ["copy", "37"], ["server"],
           ["run", "race_check.py"], ["stop"]],
    "38": [["run", "leak_check.py"], ["copy", "38"], ["run", "leak_check.py"],
           ["server"], ["run", "tryit.py", "GET", "books/1"], ["run", "tryit.py", "GET", "stats"],
           ["run", "race_check.py"], ["stop"]],
    "39": [["copy", "39"], ["run", "-m", "pytest", "-q", "test_reset_token.py"]],
    "40": [["server"], ["run", "pr_check.py"], ["stop"], ["copy", "40"], ["server"],
           ["run", "pr_check.py"], ["run", "race_check.py"], ["stop"],
           ["run", "-m", "pytest", "-q"]],
    "41": [["copy", "40"], ["server"], ["run", "snapshot.py"], ["stop"], ["copy", "41_break"],
           ["server"], ["run", "snapshot.py"], ["stop"], ["copy", "41"], ["server"],
           ["run", "snapshot.py"], ["run", "race_check.py"], ["stop"], ["run", "-m", "pytest", "-q"]],
    "42": [["server"], ["run", "tryit.py", "POST", "borrow", "book_id=1", "member=sam"],
           ["run", "tryit.py", "GET", "books/1"], ["stop"], ["run", "-m", "pytest", "-q"],
           ["copy", "40"], ["copy", "42"], ["run", "-m", "pytest", "-q"], ["server"],
           ["run", "tryit.py", "POST", "borrow", "book_id=1", "member=sam"],
           ["run", "tryit.py", "GET", "books/1"], ["run", "race_check.py"], ["stop"]],
    "43": [["server"]] + [["run", "tryit.py", "POST", "borrow", f"book_id={b}", "member=sam"]
                          for b in (1, 3, 4, 5)] + [["stop"], ["copy", "43"], ["server"]]
          + [["run", "tryit.py", "POST", "borrow", f"book_id={b}", "member=sam"] for b in (1, 3, 4, 5)]
          + [["run", "race_check.py"], ["stop"], ["run", "-m", "pytest", "-q"]],
    "44": [["rm", "snapshot.json"], ["server"], ["run", "snapshot.py"], ["run", "api_audit.py"],
           ["stop"], ["copy", "44"], ["server"], ["run", "api_audit.py", "v1"], ["stop"],
           ["server"], ["run", "snapshot.py"], ["run", "race_check.py"], ["stop"],
           ["run", "-m", "pytest", "-q"]],
    "45": [["server"]] + ATTACKS + [["stop"], ["copy", "45"], ["server"]] + ATTACKS
          + [["run", "tryit.py", "POST", "login", "name=sam", "password=pass123"], ["stop"]],
    "46": [["server"], ["run", "owasp_check.py"], ["stop"], ["copy", "46"], ["server"],
           ["run", "owasp_check.py"], ["stop"], ["server"], ["run", "snapshot.py"],
           ["run", "race_check.py"], ["stop"],
           ["run", "-m", "pytest", "-q"]],
    "47": [["run", "-m", "pytest", "-q"], ["server"], ["run", "logout_check.py"], ["stop"],
           ["file", "47", "test_api.py"], ["run", "-m", "pytest", "-q"], ["copy", "47"],
           ["run", "-m", "pytest", "-q"], ["server"], ["run", "logout_check.py"], ["stop"],
           ["server"], ["run", "snapshot.py"], ["run", "race_check.py"], ["stop"]],
    # 48: the Docker steps need Docker and the python:3.13-slim image, so replay only checks
    # that the app still works on the laptop with the HOST and SIGTERM changes.
    "48": [["copy", "48"], ["run", "-m", "pytest", "-q"], ["server"], ["run", "tryit.py", "GET", "health"],
           ["stop"]],
    "49": [["run", "-m", "pytest", "-q"], ["file", "49", "ci_local.py"],
           ["run", "ci_local.py", "--skip", "docker"], ["copy", "49"],
           ["run", "ci_local.py", "--skip", "docker"], ["server"], ["run", "owasp_check.py"],
           ["run", "race_check.py"], ["stop"]],
    "50": [["run", "data_check.py"], ["copy", "50"], ["run", "data_check.py"], ["run", "-m", "pytest", "-q"]],
    "51": [["run", "speed_check.py"], ["copy", "51"], ["run", "speed_check.py"], ["run", "-m", "pytest", "-q"]],
    "52": [["server"], ["server", "8001"], ["run", "race_check.py", "8000", "8001"], ["stop"],
           ["file", "52", "test_race.py"], ["run", "-m", "pytest", "-q", "test_race.py"], ["copy", "52"],
           ["server"], ["server", "8001"], ["run", "race_check.py", "8000", "8001"], ["stop"],
           ["server"], ["run", "snapshot.py"], ["stop"], ["run", "data_check.py"],
           ["run", "-m", "pytest", "-q"]],
    "53": [["file", "53", "release_check.py"], ["run", "release_check.py"], ["copy", "53"],
           ["run", "release_check.py"], ["server"], ["run", "owasp_check.py"], ["stop"],
           ["server"], ["run", "snapshot.py"], ["stop"]],
}

shutil.rmtree(run, ignore_errors=True)
run.mkdir(parents=True)
for f in (here / "starter").iterdir():
    shutil.copy(f, run)

servers = []  # only the servers this script started


def copy(folder):
    for f in (here / folder).iterdir():
        if f.is_file():
            shutil.copy(f, run)


def stop_servers():
    for server in servers:
        server.terminate()
        server.wait()
    servers.clear()


atexit.register(stop_servers)

for note in notes:
    if (here / f"{note}_break").exists():
        copy(f"{note}_break")
    steps = LABS.get(note, [["copy", note]])
    for step in steps:
        kind, args = step[0], step[1:]
        if kind == "copy":
            copy(args[0])
        elif kind == "file":
            shutil.copy(here / args[0] / args[1], run)
        elif kind == "rm":
            (run / args[0]).unlink(missing_ok=True)
        elif kind == "server":  # ["server"] or ["server", port]
            env = {**os.environ, "PORT": args[0]} if args else None
            servers.append(subprocess.Popen([sys.executable, "-u", "server.py"], cwd=run, env=env,
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            time.sleep(1.5)
            print(f"\n===== note {note}: server started{' on port ' + args[0] if args else ''}")
        elif kind == "stop":
            stop_servers()
        else:
            print(f"\n===== note {note}: python {' '.join(args)}", flush=True)
            subprocess.run([sys.executable, *args], cwd=run)
