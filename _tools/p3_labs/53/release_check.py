"""One command: is Pagebound ready to tag v1.0? Usage: python release_check.py
Runs every test, then starts TWO real servers on spare ports with a fresh database, and checks
what the season promised: health, access rules, and no race across servers.
"""
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

results, skipped = [], []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name:<42} {detail}")


def skip(name, why):
    skipped.append(name)
    print(f"SKIP  {name:<42} {why}")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def call(port, method, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method=method,
                                     headers=headers)
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


# 1. Every test: unit, schema, race and real-server tests
tests = subprocess.run([sys.executable, "-m", "pytest", "-q"], capture_output=True, text=True)
check("all tests pass", tests.returncode == 0, tests.stdout.strip().splitlines()[-1])

# 2. Two real servers, one fresh database, like production behind a load balancer
folder = tempfile.mkdtemp()
env = {**os.environ, "DB_PATH": os.path.join(folder, "release.db")}
ports, servers = [free_port(), free_port()], []
try:
    for port in ports:
        servers.append(subprocess.Popen([sys.executable, "server.py"], env={**env, "PORT": str(port)},
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        for _ in range(50):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/health")
                break
            except OSError:
                time.sleep(0.1)
    check("both servers answer /health", all(call(p, "GET", "/health")[0] == 200 for p in ports))

    a, b = ports
    sam = call(a, "POST", "/v1/sessions", {"name": "sam", "password": "pass123"})[1]["token"]
    alex = call(a, "POST", "/v1/sessions", {"name": "alex", "password": "alex2009"})[1]["token"]
    codes = (call(a, "GET", "/v1/members/alex/loans")[0],
             call(a, "GET", "/v1/members/alex/loans", token=sam)[0],
             call(a, "GET", "/v1/members/alex/loans", token=alex)[0])
    check("my loans: 401 / 403 / 200", codes == (401, 403, 200), " / ".join(map(str, codes)))
    call(a, "POST", "/v1/loans", {"book_id": 2, "member": "alex"}, token=sam)  # Sam tries
    titles = [loan["title"] for loan in call(a, "GET", "/v1/members/alex/loans", token=alex)[1]["items"]]
    check("nobody can borrow as someone else", titles == [], f"Alex's loans: {titles or 'none'}")
    wrong = call(a, "POST", "/v1/sessions", {"name": "sam", "password": "wrong"})[0]
    check("a wrong password is refused", wrong == 401, str(wrong))

    # 20 members, 3 copies of Dune, shared between both servers
    start_together = threading.Barrier(20)

    def borrow(i):
        start_together.wait()
        call(ports[i % 2], "POST", "/borrow", {"book_id": 1, "member": f"member{i}"})

    threads = [threading.Thread(target=borrow, args=(i,)) for i in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    book = call(b, "GET", "/books/1")[1]
    check("race: 20 members, 3 copies, 2 servers", (book["loans"], book["available"]) == (3, 0),
          f"{book['loans']} loans, {book['available']} left")
finally:
    for server in servers:
        server.terminate()
        server.wait()
    shutil.rmtree(folder, ignore_errors=True)

# 3. The steps that need extra tools. ci_local.py and GitHub run them too.
if importlib.util.find_spec("bandit"):
    scan = subprocess.run([sys.executable, "-m", "bandit", "-q", "-ll", "store.py", "server.py", "auth.py"],
                          capture_output=True, text=True)
    check("security scan (bandit)", scan.returncode == 0)
else:
    skip("security scan (bandit)", "python -m pip install bandit")

verdict = "PASS" if all(results) else "FAIL"
note = f" ({', '.join(skipped)} skipped: run it before you tag)" if skipped else ", tag v1.0"
print(f"\nRELEASE CHECK: {verdict}{note if verdict == 'PASS' else ''}")
sys.exit(0 if all(results) else 1)
