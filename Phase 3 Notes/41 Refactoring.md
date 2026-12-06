---
title: Refactoring
tags: [phase-3, craft]
aliases: [Code Smells, Legacy Code, Characterization Tests, Strangler Fig]
---

# Refactoring

← [[40 Code Reviews]] · [[Phase 3 - Start Here|Home]] · **Next:** [[42 SOLID Principles]] → · [[Software Engineering Roadmap#Refactoring|Roadmap card]]

> [!abstract] After this note, you can
> Spot code smells, improve messy code in tiny safe steps, and change old code that has no tests. You'll also refactor [[Pagebound - The Running Story|Pagebound]]'s server with a safety net, and ship release **v0.2**.

> [!bug] Incident Card · Pagebound
> **Thursday, 15:00.** `server.py` has grown one `elif` at a time: health, stats, search, books, borrow, return, login. Every new endpoint means editing two long methods, and last week's change nearly broke borrowing.
>
> A teammate tidies it up over lunch: *"Pure refactor, nothing changes."* The tests pass. They push.
>
> An hour later, the mobile team reports: *"Every book page says not found."*
>
> **Your job:** find out what the "pure refactor" changed, and learn to refactor so that nothing does.

## Lab 1 - Break It

*About 15 minutes.* The unit tests passed, because they test `store.py` and `fines.py`, and the refactor only touched `server.py`. Nothing was watching the **API**. So build a watcher first.

`snapshot.py` sends 11 requests to the running server and saves every answer: status and body. Run it again later, and it compares.

> [!example]- snapshot.py
> %% embed _tools/p3_labs/41_break/snapshot.py %%
> ```python
> """A safety net for refactoring: record what the API answers now, then compare later.
>
> First run: saves snapshot.json. Later runs: compares every answer with the saved one.
> Start the server fresh before each run, so the data is the same.
> """
> import json
> import os
> import urllib.error
> import urllib.request
>
> BASE = "http://127.0.0.1:8000"
> REQUESTS = [
>     ("GET", "/health", None), ("GET", "/books/1", None), ("GET", "/books/99", None),
>     ("GET", "/search?q=Du", None), ("POST", "/borrow", {"book_id": 1, "member": "sam"}),
>     ("POST", "/return", {"loan_id": 1}), ("POST", "/return", {"loan_id": 1}),
>     ("POST", "/return", {"loan_id": 999}), ("POST", "/login", {"name": "sam", "password": "pass123"}),
>     ("POST", "/login", {"name": "sam", "password": "wrong"}), ("GET", "/nowhere", None),
> ]
>
>
> def call(method, path, body):
>     data = json.dumps(body).encode() if body is not None else None
>     request = urllib.request.Request(BASE + path, data=data, method=method,
>                                      headers={"Content-Type": "application/json"})
>     try:
>         with urllib.request.urlopen(request) as response:
>             return [response.status, json.loads(response.read())]
>     except urllib.error.HTTPError as error:
>         return [error.code, json.loads(error.read())]
>
>
> answers = [call(*r) for r in REQUESTS]
> if not os.path.exists("snapshot.json"):
>     json.dump(answers, open("snapshot.json", "w"), indent=1)
>     print(f"Saved {len(answers)} answers to snapshot.json")
> else:
>     saved = json.load(open("snapshot.json"))
>     same = 0
>     for (method, path, _), old, new in zip(REQUESTS, saved, answers):
>         if old == new:
>             same += 1
>         else:
>             print(f"DIFFERENT  {method} {path}\n   before: {old}\n   now:    {new}")
>     print(f"{same} of {len(answers)} answers are the same")
> ```

Start the server with the code **before** the refactor (the one from [[40 Code Reviews]]), and record it:

```bash
python snapshot.py
```

```text
Saved 11 answers to snapshot.json
```

Now replace `server.py` with the teammate's quick refactor. It turns the long `if/elif` chains into a table of small functions, which is a good idea:

> [!example]- server.py, the quick refactor (complete file)
> %% embed _tools/p3_labs/41_break/server.py %%
> ```python
> import json
> import os
> import sys
> from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
> from urllib.parse import parse_qs, urlparse
>
> import stats
> from store import Store
>
> store = Store()
>
>
> # Quick refactor: each route is a small function: (query, body) -> (status, reply). Easy to read, easy to add.
> STATUS = {"ok": 201, "returned": 200, "none_left": 409, "no_such_book": 404, "no_such_loan": 404}
>
>
> def health(query, body):
>     return 200, {"status": "ok"}
>
>
> def show_stats(query, body):
>     return 200, stats.top_pages()
>
>
> def search(query, body):
>     return 200, store.search(query.get("q", ""))
>
>
> def show_book(book_id):
>     book = store.get_book(book_id)
>     return (200, book) if book else (404, {"error": "not found"})
>
>
> def borrow(query, body):
>     result = store.borrow(body["book_id"], body["member"])
>     return STATUS[result["result"]], result
>
>
> def return_book(query, body):
>     return 200, store.return_book(body["loan_id"])
>
>
> def login(query, body):
>     user = store.login(body.get("name", ""), body.get("password", ""))
>     return (200, user) if user else (401, {"error": "wrong name or password"})
>
>
> ROUTES = {
>     ("GET", "/health"): health,
>     ("GET", "/stats"): show_stats,
>     ("GET", "/search"): search,
>     ("POST", "/borrow"): borrow,
>     ("POST", "/return"): return_book,
>     ("POST", "/login"): login,
> }
>
>
> class Handler(BaseHTTPRequestHandler):
>     def reply(self, status, body):
>         data = json.dumps(body).encode()
>         self.send_response(status)
>         self.send_header("Content-Type", "application/json")
>         self.send_header("Content-Length", str(len(data)))
>         self.end_headers()
>         self.wfile.write(data)
>
>     def do_GET(self):
>         self.route("GET")
>
>     def do_POST(self):
>         self.route("POST")
>
>     def route(self, method):
>         url = urlparse(self.path)
>         query = {key: values[0] for key, values in parse_qs(url.query).items()}
>         body = {}
>         if method == "POST":
>             size = int(self.headers.get("Content-Length", 0))
>             body = json.loads(self.rfile.read(size) or b"{}")
>         else:
>             stats.record(url.path, self.headers)
>         if (method, url.path) in ROUTES:
>             status, reply = ROUTES[(method, url.path)](query, body)
>         else:
>             status, reply = 404, {"error": "not found"}
>         self.reply(status, reply)
>
>     def log_message(self, *args):
>         pass  # Keep the terminal quiet
>
>
> class Server(ThreadingHTTPServer):
>     allow_reuse_address = os.name != "nt"  # Windows: never share a port with another copy
>
>
> if __name__ == "__main__":
>     port = int(os.environ.get("PORT", "8000"))  # The environment decides, not the code
>     store.reset_demo()
>     try:
>         server = Server(("127.0.0.1", port), Handler)
>     except OSError as error:
>         sys.exit(f"Port {port} is busy. Is another Pagebound still running? ({error})")
>     print(f"Pagebound is running at http://127.0.0.1:{port}  (process {os.getpid()}, Ctrl+C to stop)")
>     try:
>         server.serve_forever()
>     except KeyboardInterrupt:
>         pass
>     finally:
>         server.server_close()  # Give the port back to the operating system
>         print("Pagebound stopped cleanly.")
> ```

Restart the server (so the data resets), and compare:

```text
DIFFERENT  GET /books/1
   before: [200, {'id': 1, 'title': 'Dune', 'copies': 3, 'available': 3, 'loans': 0}]
   now:    [404, {'error': 'not found'}]
DIFFERENT  POST /return
   before: [404, {'result': 'no_such_loan'}]
   now:    [200, {'result': 'no_such_loan'}]
DIFFERENT  POST /return
   before: [404, {'result': 'no_such_loan'}]
   now:    [200, {'result': 'no_such_loan'}]
8 of 11 answers are the same
```

> [!bug] A "pure refactor" that changed behaviour
> - `/books/1` isn't a fixed path like `/health`. The id changes, so it can't be a key in the table. The quick refactor forgot it, and **every book page** became 404.
> - Failed returns now say 200 instead of 404. Small, but the mobile app shows "Returned!" when nothing was returned.
>
> The idea was right. The **method** was wrong: one big change, with nothing watching behaviour.

## The Big Idea

**Refactoring** means improving the structure of code **without changing what it does**. It's like tidying a kitchen. You still cook the same meals, but now you can find the knives.

Code tends to get messier with every quick change. Without regular tidying, each new feature takes longer than the last, until the team can barely move.

![[refactor-steps.svg]]

> [!important] The golden rule
> **Never change behaviour and structure at the same time.** Put on your refactoring hat, or your feature hat, but not both. Commit them separately.

## When to Refactor

| Good time | Example |
|---|---|
| **Before adding a feature** | "Make the change easy, then make the easy change" |
| **While understanding code** | Rename things as you figure them out |
| **When fixing a bug** | Make the bug easy to see, then fix it |
| **Following review comments** | "This function does too much" |

**When not to:** code you'll delete soon, or code that works and that nobody needs to touch.

## Code Smells

A **code smell** is a sign that something may be wrong. It isn't always a bug, but it's worth a look.

| Smell | What it looks like | Common fix |
|---|---|---|
| **Long function** | You have to scroll to read it | Extract Function |
| **Duplicated code** | The same logic in several places | Extract Function |
| **Long parameter list** | `f(a, b, c, d, e, f)` | Group into an object |
| **Large class** | Does many unrelated jobs | Extract Class |
| **Feature envy** | A function mostly uses another class's data | Move Function |
| **Primitive obsession** | Passing money as a bare number | Make a small class |
| **Shotgun surgery** | One small change touches many files | Move things together |
| **Magic numbers** | `if age > 18` everywhere | Name the constant |
| **Deep nesting** | Many levels of `if` | Guard clauses |
| **Comments explaining messy code** | Paragraphs to explain a line | Rename, simplify |

## The Basic Moves

These small moves come from Martin Fowler's [refactoring catalog](https://refactoring.com/catalog/). Most editors, including VS Code, can do some of them automatically: right-click, and choose **Refactor**, or press **F2** to rename.

### Rename

The simplest and often the most valuable one.

```python
# Before
def calc(d):
    return d * 0.18

# After
def tax_on(price):
    return price * 0.18

print(calc(100) == tax_on(100))
```

Output:

```text
True
```

### Extract Function

Give a block of code a name. If you feel the need for a comment, you probably have a function waiting to be born.

```python
# Before
def print_invoice(items):
    # work out the total
    total = 0
    for item in items:
        total += item["price"] * item["quantity"]
    print(f"Total: {total}")

# After
def calculate_total(items):
    return sum(item["price"] * item["quantity"] for item in items)

def print_invoice_clean(items):
    print(f"Total: {calculate_total(items)}")

items = [{"price": 10, "quantity": 2}]
print_invoice(items)
print_invoice_clean(items)
```

Output:

```text
Total: 20
Total: 20
```

### Inline

The opposite. If a function or variable adds nothing, remove it.

```python
# Before
def is_adult(age):
    return age_is_at_least_18(age)

def age_is_at_least_18(age):
    return age >= 18

# After
def is_adult_clean(age):
    return age >= 18

print(is_adult(20) == is_adult_clean(20))
```

Output:

```text
True
```

### Replace Magic Number

```python
# Before
def can_rent_before(age):
    return age >= 21

# After
MINIMUM_RENTAL_AGE = 21

def can_rent_after(age):
    return age >= MINIMUM_RENTAL_AGE

print(can_rent_before(21) == can_rent_after(21))
```

Output:

```text
True
```

### Replace Conditional with Polymorphism

You learned this idea in [[26 Object-Oriented Programming#Polymorphism]]. It's useful when the same `if` chain appears in many places.

```python
# Before
def shipping_cost(kind, weight):
    if kind == "standard":
        return weight * 2
    elif kind == "express":
        return weight * 5

# After
class Standard:
    def cost(self, weight):
        return weight * 2

class Express:
    def cost(self, weight):
        return weight * 5

print(shipping_cost("express", 2), Express().cost(2))
```

Output:

```text
10 10
```

> [!warning] Don't apply it automatically
> For two simple cases in one place, the `if` is clearer. Refactor toward simplicity, not toward more classes.

## A Full Example, Step by Step

Here's real-looking messy code. It works, but it's hard to change.

```python
# file: report_v1.py
def report(data):
    r = ""
    t = 0
    for d in data:
        if d["status"] == "paid":
            a = d["amount"]
            if d["country"] == "LK":
                a = a * 1.18
            else:
                a = a * 1.05
            t = t + a
            r = r + d["name"] + ": " + str(round(a, 2)) + "\n"
    r = r + "Total: " + str(round(t, 2))
    return r
```

**Step 1: Add tests first.** We need a safety net before changing anything.

```python
# file: test_report_v1.py
from report_v1 import report

DATA = [
    {"name": "Sam", "status": "paid", "amount": 100, "country": "LK"},
    {"name": "Mei", "status": "paid", "amount": 100, "country": "SG"},
    {"name": "Ali", "status": "unpaid", "amount": 999, "country": "LK"},
]

def test_report():
    assert report(DATA) == "Sam: 118.0\nMei: 105.0\nTotal: 223.0"

def test_empty_report():
    assert report([]) == "Total: 0"
```

**Step 2: Make one small change, and run the tests.** Then the next. After a series of commits, it looks like this:

```python
# file: report_v2.py
LOCAL_TAX = 1.18
FOREIGN_TAX = 1.05

def with_tax(amount, country):
    rate = LOCAL_TAX if country == "LK" else FOREIGN_TAX
    return amount * rate

def report(orders):
    paid = [order for order in orders if order["status"] == "paid"]
    lines = []
    total = 0
    for order in paid:
        amount = with_tax(order["amount"], order["country"])
        total += amount
        lines.append(f"{order['name']}: {round(amount, 2)}")
    lines.append(f"Total: {round(total, 2)}")
    return "\n".join(lines)
```

```python
# file: test_report_v2.py
from report_v2 import report

DATA = [
    {"name": "Sam", "status": "paid", "amount": 100, "country": "LK"},
    {"name": "Mei", "status": "paid", "amount": 100, "country": "SG"},
    {"name": "Ali", "status": "unpaid", "amount": 999, "country": "LK"},
]

def test_report():
    assert report(DATA) == "Sam: 118.0\nMei: 105.0\nTotal: 223.0"

def test_empty_report():
    assert report([]) == "Total: 0"
```

The same tests pass, so behaviour didn't change. And now changing a tax rate is a one-line edit.

**The commit history tells the story:**

```text
Add tests for report
Rename variables in report
Extract with_tax
Name the tax rates as constants
Replace string building with a list of lines
```

## Working with Legacy Code

**Legacy code** is code without tests. Adding tests needs changes, and safe changes need tests. Here's how to break out of that trap.

### Characterization Tests

You don't know if the old behaviour is **right**, but others may rely on it. So first, record what it **actually does**, even if it looks odd.

```mermaid
flowchart LR
    A[Call the old code] --> B[Write down its output]
    B --> C[Make that a test]
    C --> D[Now refactor safely]
```

```python
# file: legacy.py
def mystery(n):
    x = 0
    while n > 0:
        x = x + n % 10
        n = n // 10
    return x if x < 10 else mystery(x)
```

```python
# file: test_legacy.py
from legacy import mystery

# These record what the code does today. We're not saying it's right.
def test_mystery_single_digit():
    assert mystery(5) == 5

def test_mystery_two_digits():
    assert mystery(38) == 2

def test_mystery_zero():
    assert mystery(0) == 0

def test_mystery_large():
    assert mystery(99999) == 9
```

Now you can restructure it, and the tests will tell you if anything changed. If you find a real bug, fix it **separately**, and mention it, since someone might depend on it.

### Lab 2 - Fix It

*About 20 minutes.* `snapshot.py` **is** a characterization test: it records what the code does today, right or wrong, so you notice any change. Now refactor again, in small steps. Restart the server and run `snapshot.py` after **each** step: you want `11 of 11` every time. If not, undo that one small step.

1. Move the body-reading into one `route()` method that `do_GET` and `do_POST` both call.
2. Turn each `if` branch into a small function that returns `(status, reply)`.
3. Put the fixed paths in a `ROUTES` table. Keep `/books/<id>` as its own branch, because its path changes.
4. Use **one** `STATUS` table for every result, so borrow and return can't disagree.

![[p3-snapshot-net.svg]]

> [!example]- server.py after the careful refactor (complete file)
> %% embed _tools/p3_labs/41/server.py %%
> ```python
> import json
> import os
> import sys
> from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
> from urllib.parse import parse_qs, urlparse
>
> import stats
> from store import Store
>
> store = Store()
>
>
> # Each route is a small function: (query, body) -> (status, reply). Easy to read, easy to add.
> STATUS = {"ok": 201, "returned": 200, "none_left": 409, "no_such_book": 404, "no_such_loan": 404}
>
>
> def health(query, body):
>     return 200, {"status": "ok"}
>
>
> def show_stats(query, body):
>     return 200, stats.top_pages()
>
>
> def search(query, body):
>     return 200, store.search(query.get("q", ""))
>
>
> def show_book(book_id):
>     book = store.get_book(book_id)
>     return (200, book) if book else (404, {"error": "not found"})
>
>
> def borrow(query, body):
>     result = store.borrow(body["book_id"], body["member"])
>     return STATUS[result["result"]], result
>
>
> def return_book(query, body):
>     result = store.return_book(body["loan_id"])
>     return STATUS[result["result"]], result
>
>
> def login(query, body):
>     user = store.login(body.get("name", ""), body.get("password", ""))
>     return (200, user) if user else (401, {"error": "wrong name or password"})
>
>
> ROUTES = {
>     ("GET", "/health"): health,
>     ("GET", "/stats"): show_stats,
>     ("GET", "/search"): search,
>     ("POST", "/borrow"): borrow,
>     ("POST", "/return"): return_book,
>     ("POST", "/login"): login,
> }
>
>
> class Handler(BaseHTTPRequestHandler):
>     def reply(self, status, body):
>         data = json.dumps(body).encode()
>         self.send_response(status)
>         self.send_header("Content-Type", "application/json")
>         self.send_header("Content-Length", str(len(data)))
>         self.end_headers()
>         self.wfile.write(data)
>
>     def do_GET(self):
>         self.route("GET")
>
>     def do_POST(self):
>         self.route("POST")
>
>     def route(self, method):
>         url = urlparse(self.path)
>         query = {key: values[0] for key, values in parse_qs(url.query).items()}
>         body = {}
>         if method == "POST":
>             size = int(self.headers.get("Content-Length", 0))
>             body = json.loads(self.rfile.read(size) or b"{}")
>         else:
>             stats.record(url.path, self.headers)
>         if method == "GET" and url.path.startswith("/books/"):
>             status, reply = show_book(int(url.path.split("/")[-1]))
>         elif (method, url.path) in ROUTES:
>             status, reply = ROUTES[(method, url.path)](query, body)
>         else:
>             status, reply = 404, {"error": "not found"}
>         self.reply(status, reply)
>
>     def log_message(self, *args):
>         pass  # Keep the terminal quiet
>
>
> class Server(ThreadingHTTPServer):
>     allow_reuse_address = os.name != "nt"  # Windows: never share a port with another copy
>
>
> if __name__ == "__main__":
>     port = int(os.environ.get("PORT", "8000"))  # The environment decides, not the code
>     store.reset_demo()
>     try:
>         server = Server(("127.0.0.1", port), Handler)
>     except OSError as error:
>         sys.exit(f"Port {port} is busy. Is another Pagebound still running? ({error})")
>     print(f"Pagebound is running at http://127.0.0.1:{port}  (process {os.getpid()}, Ctrl+C to stop)")
>     try:
>         server.serve_forever()
>     except KeyboardInterrupt:
>         pass
>     finally:
>         server.server_close()  # Give the port back to the operating system
>         print("Pagebound stopped cleanly.")
> ```

```text
11 of 11 answers are the same
```

Look at what you gained. Adding an endpoint is now **one small function and one line** in `ROUTES`. The status codes live in one place. And each function can be read on its own.

Run everything else too: `python -m pytest -q` says `13 passed`, and `race_check.py` still says `BOSS CHECK: PASS`.

> [!tip] Keep the safety net
> Commit `snapshot.py`. When you *mean* to change behaviour (a new field, a new status code), delete `snapshot.json` and record it again, in the same pull request, so reviewers can see the change. In [[47 Integration Testing]] you'll turn this idea into proper tests.

> [!success] Fixed, and proven
> Commit in four small commits, one per step, and open a pull request. Add to `LOG.md`:
>
> ```markdown
> ## 41 - A "pure refactor" broke every book page
> - **What broke:** /books/<id> returned 404; failed returns said 200.
> - **Why:** one big change, and no test watched the API's answers.
> - **Fix:** snapshot.py records 11 answers; refactored in 4 small steps, 11 of 11 the same after each.
> ```

### Boss Check: Release v0.2

Part 2 is done. You walked a ticket through the whole lifecycle (39), caught bugs in review (40), and reshaped the server without changing what it does (41). The boss check: **a pull request with a review is merged, and the tests are still green.**

```bash
python -m pytest -q
```

```text
.............                                                            [100%]
13 passed in 0.51s
```

Merge the refactor's pull request after a review, then tag the release on `main`:

```bash
git switch main
git pull
git tag v0.2
git push --tags
```

### Seams - Making Old Code Testable

A **seam** is a place where you can change behaviour without editing the code around it. The common trick is to pass the hard dependency in.

```python
import datetime

# Before: impossible to test, because it uses the real clock
def greeting_before():
    hour = datetime.datetime.now().hour
    return "Good morning" if hour < 12 else "Good afternoon"

# After: the default keeps old callers working, and tests can pass a time
def greeting(now=None):
    now = now or datetime.datetime.now()
    return "Good morning" if now.hour < 12 else "Good afternoon"

print(greeting(datetime.datetime(2026, 1, 1, 9)))
print(greeting(datetime.datetime(2026, 1, 1, 15)))
```

Output:

```text
Good morning
Good afternoon
```

## Big Refactors

### Branch by Abstraction

To replace something that's used in many places:

1. Add a layer in front of the old thing.
2. Make all callers use the layer.
3. Build the new thing behind that layer.
4. Switch over, maybe with a [[49 Continuous Integration and Delivery#Feature Flags|flag]].
5. Remove the old thing and, if it isn't useful, the layer.

The code can ship at every step.

### The Strangler Fig

![[strangler-fig.svg]]

A strangler fig grows around a tree, until it eventually replaces it. Instead of a risky rewrite of the entire system, you put a router in front, and move one feature at a time to the new code.

> [!danger] Beware the big rewrite
> "Let's throw it away and start over" is tempting, and it often goes badly. The old code contains years of fixes that nobody remembers. Meanwhile, the old system keeps changing, and customers get nothing new for months. Prefer step-by-step replacement.

## Making Time for It

- **Include it in your work.** Tidying is part of the task, not a separate request. "Make the change easy" is simply how you add a feature.
- **Explain the value in business terms.** Not "this code is ugly", but "this module causes half of our bugs, and each change takes a week". See [[Software Engineering Roadmap#Technical Debt|Technical Debt]].
- **The Boy Scout Rule:** leave code a little better than you found it.

## Common Mistakes

> [!warning] Watch out for these
> - Refactoring with no tests
> - Mixing a refactor and a feature in a single pull request
> - Huge changes that nobody can review
> - Fixing "bugs" that other code relies on, without telling anyone
> - Chasing elegance in code that nobody needs to change
> - Trying a full rewrite when small steps would do

## Practice

**1. Name the smell.**

```python
def create_user(name, email, age, city, country, phone, is_admin, newsletter):
    return name

print(create_user("Sam", "a@example.com", 20, "Kandy", "LK", "077", False, True))
```

> [!example]- Answer to question 1
> **Long parameter list.** It's easy to swap two values by mistake. Group them in a dataclass, or use keyword arguments.

**2. Refactor.** Extract the duplication, and keep the results the same.

```python
def student_report(marks):
    best = marks[0]
    for mark in marks:
        if mark > best:
            best = mark
    return f"Best mark: {best}"

def sales_report(sales):
    best = sales[0]
    for sale in sales:
        if sale > best:
            best = sale
    return f"Best sale: {best}"

print(student_report([1, 3]), sales_report([5, 2]))
```

> [!example]- Answer to question 2
> Python already has this function, so you can simply use it.
> ```python
> def student_report(marks):
>     return f"Best mark: {max(marks)}"
>
> def sales_report(sales):
>     return f"Best sale: {max(sales)}"
>
> print(student_report([1, 3]), sales_report([5, 2]))
> ```
>
> Output:
>
> ```text
> Best mark: 3 Best sale: 5
> ```

**3. Characterize.** What does `mystery` from this note do? (Try some numbers before opening the answer.)

> [!example]- Answer to question 3
> It adds the digits repeatedly until one digit is left. It's called the **digital root**. 38 → 3 + 8 = 11 → 1 + 1 = 2. Now you could rename it `digital_root`, and the tests would still pass.

**4. Commit plan.** You need to add discount codes to a messy checkout function. List your pull requests in order.

> [!example]- Answer to question 4
> 1. Add characterization tests.
> 2. Refactor: extract `calculate_total`, with no behaviour change.
> 3. Add discount codes, with new tests.

**5. Roadmap exercise.** Take an untested module, such as old code of yours. Add characterization tests, then refactor it step by step with one commit per move.

## Can You Do This?

- [ ] Record an API's answers before refactoring, and compare after each step
- [ ] Name at least six code smells
- [ ] Use Rename, Extract Function and Inline
- [ ] Refactor in tiny steps, with tests passing throughout
- [ ] Keep refactors and features in separate commits
- [ ] Write characterization tests for old code
- [ ] Create a seam to test hard-to-test code
- [ ] Explain the strangler fig, and the risks of a rewrite

## Summary

> [!success] Remember
> - Refactoring **changes structure, not behaviour**.
> - **Tests first**, then tiny steps.
> - **Characterize** legacy code before changing it. A snapshot of the API's answers is a quick start.
> - **Replace gradually.** Avoid big rewrites.

**Next:** [[42 SOLID Principles]] →
