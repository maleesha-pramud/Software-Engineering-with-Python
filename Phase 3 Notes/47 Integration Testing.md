---
title: Integration Testing
tags: [phase-3, testing]
aliases: [Integration Tests, Test Pyramid, Contract Testing, Testcontainers]
---

# Integration Testing

← [[46 OWASP Top 10]] · [[Phase 3 - Start Here|Home]] · **Next:** [[48 Docker]] → · [[Software Engineering Roadmap#Integration Testing|Roadmap card]]

> [!abstract] After this note, you can
> Test that the parts of your system really work together, using real dependencies, without making your tests slow or flaky. You'll also catch a [[Pagebound - The Running Story|Pagebound]] bug that 27 green unit tests missed, with tests that start the real server.

> [!bug] Incident Card · Pagebound
> **Wednesday, 16:00.** A teammate shipped "Log out" for the phone app yesterday: unit test written, all 27 tests green, review approved. Today the mobile team writes: *"Log out shows an error, and the member stays logged in. On a shared library computer, the next person can see their loans."*
>
> **Your job:** find out how a feature with a passing test can be broken, and make sure the tests would catch it next time.

## Lab 1 - Break It

*About 10 minutes.* Here's yesterday's change. `Sessions` got a method that forgets a token:

```python
    def end(self, header):
        """Log out: forget the token, so it stops working."""
        token = (header or "").removeprefix("Bearer ")
        return self.users.pop(token, None) is not None
```

`server.py` got a route, and a branch in `route()` for `DELETE /v1/sessions`:

```python
def v1_logout(auth_header):
    if not sessions.end(auth_header):
        return error(401, "not_logged_in", "Log in first.")
    return 200, {"logged_out": True}
```

```python
        elif method == "DELETE" and url.path == "/v1/sessions":
            status, reply = v1_logout(self.headers.get("Authorization"))
```

And `test_auth.py` got a unit test:

```python
def test_logging_out_ends_the_session():
    sessions = Sessions()
    token = sessions.start({"name": "sam"})
    assert sessions.end(f"Bearer {token}")
    assert sessions.user_for(f"Bearer {token}") is None
```

Run the tests, the way the teammate did:

```bash
python -m pytest -q
```

```text
...........................                                              [100%]
27 passed in 2.47s
```

All green. Now do what the phone does. Start the server, and run `logout_check.py`. It logs in as sam, presses "Log out", then tries the old token again:

> [!example]- logout_check.py
> %% embed _tools/p3_labs/47_break/logout_check.py %%
> ```python
> """Lab: does 'Log out' really log you out? Start the server first. Usage: python logout_check.py"""
> import json
> import re
> import urllib.error
> import urllib.request
>
> BASE = "http://127.0.0.1:8000"
>
>
> def call(method, path, body=None, token=None):
>     headers = {"Content-Type": "application/json"}
>     if token:
>         headers["Authorization"] = f"Bearer {token}"
>     data = json.dumps(body).encode() if body is not None else None
>     request = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
>     try:
>         with urllib.request.urlopen(request) as response:
>             return response.status, response.read().decode()
>     except urllib.error.HTTPError as error:
>         return error.code, error.read().decode()
>
>
> status, body = call("POST", "/v1/sessions", {"name": "sam", "password": "pass123"})
> token = json.loads(body)["token"]
> print("1. Sam logs in:            ", status)
> print("2. Sam opens 'My loans':   ", call("GET", "/v1/members/sam/loans", token=token)[0])
> status, body = call("DELETE", "/v1/sessions", token=token)
> message = re.search(r"Message: (.*?)\.<", body)  # http.server's own HTML error page
> print("3. Sam presses 'Log out':  ", status, message.group(1) if message else body)
> print("4. The old token, again:   ", call("GET", "/v1/members/sam/loans", token=token)[0],
>       "(should be 401)")
> ```

```text
1. Sam logs in:             201
2. Sam opens 'My loans':    200
3. Sam presses 'Log out':   501 Unsupported method ('DELETE')
4. The old token, again:    200 (should be 401)
```

**501 Not Implemented.** Python's `BaseHTTPRequestHandler` calls `do_GET` for a GET and `do_POST` for a POST. For a DELETE it looks for `do_DELETE`, and there isn't one. So the request never reached `route()`, and the new branch never ran.

> [!bug] The logic was tested. The wiring wasn't.
> The unit test called `sessions.end()` directly, so it proved the *logic* works. Nothing tested the path a real request takes: HTTP method → handler → route → session. Every piece passed alone, and the whole thing failed. That gap is what this note is about.


## The Big Idea

Each part of a car can pass its own test, and the car can still fail when you put them together. [[11 Unit Testing Basics|Unit tests]] check the parts alone. **Integration tests** check that they work together.

Many real bugs live at the boundaries: a typo in SQL, a wrong column name, a date in the wrong format. Unit tests with fake databases can't catch those.

![[test-pyramid.svg]]

![[integration-scope.svg]]

| | Unit | Integration | End-to-end |
|---|---|---|---|
| **Speed** | Milliseconds | Up to seconds | Seconds to minutes |
| **Tells you** | This logic is right | These parts fit together | A user's journey works |
| **When it fails** | Exact location | A small area | Could be anywhere |
| **How many** | Many | Some | A few |

## What an Integration Test Looks Like

**The code under test:** a small repository, with real SQL.

```python
# file: bookstore.py
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id    INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    year  INTEGER NOT NULL CHECK (year > 0)
);
"""

class BookStore:
    def __init__(self, db):
        self.db = db
        self.db.executescript(SCHEMA)

    def add(self, title, year):
        with self.db:
            cursor = self.db.execute("INSERT INTO books (title, year) VALUES (?, ?)", (title, year))
        return cursor.lastrowid

    def find_by_year(self, year):
        rows = self.db.execute("SELECT title FROM books WHERE year = ? ORDER BY title", (year,))
        return [row[0] for row in rows]
```

**The test uses a real database,** so it really runs the SQL.

```python
# file: test_bookstore.py
import sqlite3

import pytest

from bookstore import BookStore

@pytest.fixture
def store(tmp_path):
    db = sqlite3.connect(tmp_path / "test.db")
    yield BookStore(db)
    db.close()

def test_add_then_find(store):
    store.add("SQL Fun", 2024)
    assert store.find_by_year(2024) == ["SQL Fun"]

def test_results_are_sorted(store):
    store.add("Zebra", 2024)
    store.add("Apple", 2024)
    assert store.find_by_year(2024) == ["Apple", "Zebra"]

def test_database_rejects_a_bad_year(store):
    with pytest.raises(sqlite3.IntegrityError):
        store.add("Old", -5)

def test_each_test_starts_empty(store):
    assert store.find_by_year(2024) == []
```

A **fixture** prepares what a test needs, and cleans up afterward. `tmp_path` gives each test its own new folder, so tests can't affect one another.

**These catch what mocks can't:** a misspelled column, a broken constraint, or wrong SQL syntax.

## Testing a Real HTTP API

Start the actual server on a free port, and send real requests. You did this in [[34 Phase 2 Final Project]].

```mermaid
sequenceDiagram
    participant T as Test
    participant S as Real server, on a free port
    participant D as Real test database
    T->>S: POST /books
    S->>D: INSERT
    D->>S: OK
    S->>T: 201 and JSON
    T->>T: Check status and body
```

```python
# file: test_http_api.py
import json
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"status": "ok"}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass

@pytest.fixture
def base_url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()

def test_health_check(base_url):
    with urllib.request.urlopen(f"{base_url}/health") as response:
        assert response.status == 200
        assert response.headers["Content-Type"] == "application/json"
        assert json.loads(response.read()) == {"status": "ok"}
```

Port `0` asks the OS for any free port, so tests won't clash.

### Lab 2 - Fix It

![[p3-real-server-test.svg]]

*About 20 minutes.* Write tests that start the **real** Pagebound server and talk to it over HTTP, like the phone does. Two things make that safe and repeatable:

- **Its own database.** The tests mustn't touch your `pagebound.db`. Add one line to `server.py`, so the environment can choose the file (as `PORT` does since [[36 Operating Systems]]):

  ```python
  store = Store(os.environ.get("DB_PATH", "pagebound.db"))  # Tests use their own database
  ```

- **A free port.** Your own server may already be using 8000. Binding to port `0` asks the operating system for any free port.

A pytest **fixture** with `scope="module"` starts the server once for all the tests in the file, waits until `/health` answers, and stops it at the end:

> [!example]- test_api.py (new)
> %% embed _tools/p3_labs/47/test_api.py %%
> ```python
> """Integration tests: start the REAL server, on a spare port, with its own empty database,
> and talk to it over HTTP, exactly like the phone app does."""
> import json
> import os
> import socket
> import subprocess
> import sys
> import time
> import urllib.error
> import urllib.request
>
> import pytest
>
>
> def free_port():
>     with socket.socket() as s:
>         s.bind(("127.0.0.1", 0))  # Port 0: "operating system, pick any free port"
>         return s.getsockname()[1]
>
>
> @pytest.fixture(scope="module")
> def api(tmp_path_factory):
>     port = free_port()
>     env = {**os.environ, "PORT": str(port), "DB_PATH": str(tmp_path_factory.mktemp("db") / "test.db")}
>     server = subprocess.Popen([sys.executable, "server.py"], env=env,
>                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
>     base = f"http://127.0.0.1:{port}"
>     for _ in range(50):  # Wait until it answers (at most 5 seconds)
>         try:
>             urllib.request.urlopen(base + "/health")
>             break
>         except OSError:
>             time.sleep(0.1)
>     yield base
>     server.terminate()
>     server.wait()
>
>
> def call(base, method, path, body=None, token=None):
>     headers = {"Content-Type": "application/json"}
>     if token:
>         headers["Authorization"] = f"Bearer {token}"
>     data = json.dumps(body).encode() if body is not None else None
>     request = urllib.request.Request(base + path, data=data, method=method, headers=headers)
>     try:
>         with urllib.request.urlopen(request) as response:
>             return response.status, json.loads(response.read())
>     except urllib.error.HTTPError as error:
>         text = error.read()
>         return error.code, json.loads(text) if text.startswith(b"{") else text.decode()[:60]
>
>
> def log_in(api, name, password):
>     status, reply = call(api, "POST", "/v1/sessions", {"name": name, "password": password})
>     assert status == 201
>     return reply["token"]
>
>
> def test_health(api):
>     assert call(api, "GET", "/health") == (200, {"status": "ok"})
>
>
> def test_a_member_sees_their_own_loans(api):
>     alex = log_in(api, "alex", "alex2009")
>     call(api, "POST", "/v1/loans", {"book_id": 2, "member": "alex"})
>     status, reply = call(api, "GET", "/v1/members/alex/loans", token=alex)
>     assert status == 200
>     assert [loan["title"] for loan in reply["items"]] == ["Emma"]
>
>
> def test_nobody_sees_someone_elses_loans(api):
>     sam = log_in(api, "sam", "pass123")
>     assert call(api, "GET", "/v1/members/alex/loans", token=sam)[0] == 403
>     assert call(api, "GET", "/v1/members/alex/loans")[0] == 401
>
>
> def test_log_out_really_logs_you_out(api):
>     sam = log_in(api, "sam", "pass123")
>     assert call(api, "DELETE", "/v1/sessions", token=sam)[0] == 200
>     assert call(api, "GET", "/v1/members/sam/loans", token=sam)[0] == 401
> ```

Run them before fixing anything:

```bash
python -m pytest -q
```

```text
>       assert call(api, "DELETE", "/v1/sessions", token=sam)[0] == 200
E       assert 501 == 200

test_api.py:79: AssertionError
=========================== short test summary info ===========================
FAILED test_api.py::test_log_out_really_logs_you_out - assert 501 == 200
1 failed, 30 passed in 5.89s
```

The new test catches the bug. **Now** fix it: two lines in the `Handler` class of `server.py`:

```python
    def do_DELETE(self):
        self.route("DELETE")
```

```text
...............................                                          [100%]
31 passed in 3.26s
```

`logout_check.py` agrees: `3. Sam presses 'Log out':   200 {"logged_out": true}` and `4. The old token, again:   401`. The snapshot is still 11 of 11.

> [!tip] Red first, then green
> You ran the new test **before** the fix and watched it fail. That proves it can catch the bug. A test you've never seen fail might be testing nothing.

> [!success] Fixed, and proven
> Commit, and add to `LOG.md`:
>
> ```markdown
> ## 47 - Log out didn't log you out
> - **What broke:** DELETE /v1/sessions answered 501, and the token kept working.
> - **Why:** the Handler had no do_DELETE, so the request never reached route().
>   The unit test called sessions.end() directly, so it never saw the HTTP path.
> - **Fix:** added do_DELETE. New test_api.py starts the real server on a free port, with its own
>   database (DB_PATH), and tests 4 real journeys. 31 tests in total.
> ```

## Use the Same Database as Production

SQLite is great for learning, but if production uses PostgreSQL, test on PostgreSQL. Different databases behave differently, so a fake or substitute can hide real bugs.

**Testcontainers** starts a real database in [[48 Docker|Docker]] for each test run, and then throws it away. It needs Docker to be running.

```python
# Needs: python -m pip install "testcontainers[postgres]" "psycopg[binary]"
from testcontainers.postgres import PostgresContainer
import psycopg

def test_with_real_postgres():
    with PostgresContainer("postgres:17") as postgres:
        url = postgres.get_connection_url(driver=None)
        with psycopg.connect(url) as db:
            db.execute("CREATE TABLE books (title TEXT NOT NULL)")
            db.execute("INSERT INTO books VALUES ('SQL Fun')")
            assert db.execute("SELECT count(*) FROM books").fetchone()[0] == 1
```

See [Testcontainers](https://testcontainers.com/) for details and other languages.

## What to Fake, and What to Keep Real

```mermaid
flowchart TD
    A{Is this dependency yours?} -->|Yes: your database, your queue| B[Use the real thing]
    A -->|No: Stripe, email, SMS| C{Can it be used safely in tests?}
    C -->|Has a sandbox| D[Use the sandbox in a few tests]
    C -->|No| E[Use a fake at your own boundary]
```

**Don't call real external services in normal tests.** They're slow and can be down, and they could charge real money or email real people. Instead, fake them at a boundary that you own. That's [[42 SOLID Principles#D - Dependency Inversion|dependency inversion]] paying off.

```python
class FakeEmailClient:
    def __init__(self):
        self.sent = []

    def send(self, to, subject):
        self.sent.append((to, subject))

class SignupService:
    def __init__(self, email_client):
        self.email_client = email_client

    def signup(self, address):
        self.email_client.send(address, "Welcome!")

fake = FakeEmailClient()
SignupService(fake).signup("sam@example.com")
print(fake.sent)
```

Output:

```text
[('sam@example.com', 'Welcome!')]
```

## Managing Test Data

Bad test data is a leading cause of flaky and confusing tests.

| Rule | Why |
|---|---|
| **Each test creates what it needs** | You can read the test, and see everything that matters |
| **Tests never depend on each other** | They can run in any order, or in parallel |
| **No shared, long-lived test database** | Old data causes mystery failures |
| **Never use real customer data** | It's a privacy risk |

**Builders** keep tests short, by filling in the details that don't matter:

```python
def make_book(**overrides):
    book = {"title": "Any Title", "year": 2024, "author": "Any Author"}
    book.update(overrides)
    return book

print(make_book())
print(make_book(year=1999))
```

Output:

```text
{'title': 'Any Title', 'year': 2024, 'author': 'Any Author'}
{'title': 'Any Title', 'year': 1999, 'author': 'Any Author'}
```

The second call shows clearly that **the year matters** in that test.

### How to Isolate Tests

| Method | Speed | Notes |
|---|---|---|
| **Rollback after each test** | Fastest | Run each test in a transaction, then roll back |
| **New temporary database** | Good | Simplest. Used above |
| **Truncate tables** | Medium | Empty the tables between tests |

## Contract Testing

Your service calls another team's service. An end-to-end test with both is slow and fragile. A **contract test** checks only the agreement between them.

```mermaid
flowchart LR
    A[Consumer] -->|Says what it needs| B[The contract]
    C[Provider] -->|Tested against it| B
```

```python
CONTRACT = {"id": int, "title": str, "year": int}

def check_contract(response):
    problems = []
    for field, expected_type in CONTRACT.items():
        if field not in response:
            problems.append(f"missing {field}")
        elif not isinstance(response[field], expected_type):
            problems.append(f"{field} should be {expected_type.__name__}")
    return problems

print(check_contract({"id": 1, "title": "SQL Fun", "year": 2024, "extra": "ok"}))
print(check_contract({"id": "1", "title": "SQL Fun"}))
```

Output:

```text
[]
['id should be int', 'missing year']
```

Extra fields are fine, as [[44 API Design#Changing an API Safely|adding is safe]]. Tools such as [Pact](https://docs.pact.io/) do this properly, across teams.

## Flaky Tests

A **flaky test** sometimes passes and sometimes fails, with no code change. It's poison, because people soon stop trusting all the tests.

| Cause | Bad | Fix |
|---|---|---|
| **Timing** | `time.sleep(2)`, then check | Wait in a loop until ready, with a timeout |
| **Shared state** | Tests use the same data | Fresh data for each test |
| **Order** | Test B needs test A to run first | Make each test independent |
| **Real clock** | Fails at midnight or at month end | Pass the time in |
| **Randomness** | Different data each time | Fix the random seed |
| **Fixed ports** | Port 8000 is taken | Use port 0 |

```python
import time

def wait_until(condition, timeout=2.0, interval=0.01):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(interval)
    return False

start = time.monotonic()
print(wait_until(lambda: time.monotonic() - start > 0.05))
print(wait_until(lambda: False, timeout=0.05))
```

Output:

```text
True
False
```

> [!important] Fix flaky tests, or remove them
> Don't just press "re-run". Find the cause. If you can't fix one soon, take it out of the main pipeline, and open a ticket. A red build must always mean something.

## Run Them in CI

Integration tests should run on each change. See [[49 Continuous Integration and Delivery]].

```bash
python -m pytest tests/unit
python -m pytest tests/integration
```

Run the fast ones first, so you hear about simple problems quickly.

## Common Mistakes

> [!warning] Watch out for these
> - Mocking everything, so that nothing real gets tested
> - Using SQLite in tests when production uses PostgreSQL
> - Tests that share data
> - Using `sleep` to wait for things
> - Calling real payment or email services
> - Too many slow end-to-end tests, and too few integration tests

## Practice

**1. Which kind?** Unit, integration or end-to-end?
- `calculate_tax(100)` returns 18
- A repository saves a row, and reads it back from a real database
- A browser signs up, logs in and buys something

> [!example]- Answer to question 1
> Unit, integration, end-to-end.

**2. Spot the flakiness.** Why will this test sometimes fail?

```python
import datetime

def test_is_weekday():
    assert datetime.date.today().weekday() < 5
```

> [!example]- Answer to question 2
> It fails every weekend! It depends on the real clock. Pass the date in as a parameter, and test fixed dates.

**3. Fake or real?** For each, what would you use in a normal test run?
- Your own PostgreSQL database
- A payment provider
- Your own Redis cache

> [!example]- Answer to question 3
> Real, using Testcontainers. A fake at your boundary, with a few sandbox tests. Real.

**4. Write tests.** Write integration tests for a `delete(book_id)` method on `BookStore`, covering a book that exists and one that doesn't.

> [!example]- Answer to question 4
> ```python
> import sqlite3
>
> db = sqlite3.connect(":memory:")
> db.execute("CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT)")
>
> def delete(book_id):
>     with db:
>         return db.execute("DELETE FROM books WHERE id = ?", (book_id,)).rowcount > 0
>
> db.execute("INSERT INTO books (title) VALUES ('A')")
> print(delete(1))
> print(delete(1))
> ```
>
> Output:
>
> ```text
> True
> False
> ```

**5. Roadmap exercise.** Test your API against a real PostgreSQL in Docker, and run it in CI.

## Can You Do This?

- [ ] Explain the test pyramid
- [ ] Say what integration tests catch that unit tests miss
- [ ] Write tests with fixtures and a real database
- [ ] Test a real HTTP server on a free port
- [ ] Catch a wiring bug in Pagebound that unit tests missed, with a fixture that starts the real server
- [ ] Decide what to fake, and what to keep real
- [ ] Keep test data isolated
- [ ] Find and fix a flaky test
- [ ] Explain contract testing

## Summary

> [!success] Remember
> - **Test what you own for real. Fake what you don't.**
> - Each test **creates its own data**.
> - Use the **same database** as production.
> - **A flaky test is a bug.** Fix it.

**Next:** [[48 Docker]] →
