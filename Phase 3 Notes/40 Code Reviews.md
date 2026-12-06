---
title: Code Reviews
tags: [phase-3, process]
aliases: [Pull Request Reviews, PR Reviews]
---

# Code Reviews

← [[39 Software Development Lifecycle]] · [[Phase 3 - Start Here|Home]] · **Next:** [[41 Refactoring]] → · [[Software Engineering Roadmap#Code Reviews|Roadmap card]]

> [!abstract] After this note, you can
> Write pull requests that are easy to review, find real problems in other people's code, and give feedback that helps instead of hurts. You'll also review a real pull request for [[Pagebound - The Running Story|Pagebound]], catch three bugs before they reach members, and help fix them.

> [!bug] Incident Card · Pagebound
> **Monday, 11:00.** Members can borrow books, but there's no way to **give them back**. Alex, a new teammate, opens pull request #2: *"Add returns. Small change, should be quick to approve!"*
>
> The code looks short and tidy. It's tempting to click **Approve** after a glance. Last week someone did exactly that, and the bug reached members.
>
> **Your job:** review the pull request properly: read it, run it, and poke at the edges.

## Lab 1 - Break It

*About 15 minutes.* Here is Alex's change, as a **diff**: lines starting with `-` were removed, lines with `+` were added.

> [!example]- pr_return.diff (Alex's pull request)
> %% embed _tools/p3_labs/40_break/pr_return.diff %%
> ```diff
> diff --git a/store.py b/store.py
> --- a/store.py
> +++ b/store.py
> @@ -49,13 +49,19 @@ class Store:
>              with self.connect() as db:
>                  row = db.execute("SELECT available FROM books WHERE id = ?", (book_id,)).fetchone()
>                  if row is None:
> -                    return "no_such_book"
> +                    return {"result": "no_such_book"}
>                  if row[0] < 1:
> -                    return "none_left"
> +                    return {"result": "none_left"}
>                  time.sleep(0.01)  # Pretend: check the member's fines, and so on
>                  db.execute("UPDATE books SET available = ? WHERE id = ?", (row[0] - 1, book_id))
> -                db.execute("INSERT INTO loans (book_id, member) VALUES (?, ?)", (book_id, member))
> -                return "ok"
> +                cursor = db.execute("INSERT INTO loans (book_id, member) VALUES (?, ?)", (book_id, member))
> +                return {"result": "ok", "loan_id": cursor.lastrowid}
> +
> +    def return_book(self, loan_id):
> +        with self.connect() as db:
> +            book_id = db.execute(f"SELECT book_id FROM loans WHERE id = {loan_id}").fetchone()[0]
> +            db.execute("UPDATE books SET available = available + 1 WHERE id = ?", (book_id,))
> +        return {"result": "returned"}
>
>      def search(self, text):
>          with self.connect() as db:
> diff --git a/server.py b/server.py
> --- a/server.py
> +++ b/server.py
> @@ -40,8 +40,10 @@ class Handler(BaseHTTPRequestHandler):
>          data = json.loads(self.rfile.read(size) or b"{}")
>          if self.path == "/borrow":
>              result = store.borrow(data["book_id"], data["member"])
> -            status = {"ok": 201, "none_left": 409, "no_such_book": 404}[result]
> -            self.reply(status, {"result": result})
> +            status = {"ok": 201, "none_left": 409, "no_such_book": 404}[result["result"]]
> +            self.reply(status, result)
> +        elif self.path == "/return":
> +            self.reply(200, store.return_book(data["loan_id"]))
>          elif self.path == "/login":
>              user = store.login(data.get("name", ""), data.get("password", ""))
>              self.reply(200 if user else 401, user or {"error": "wrong name or password"})
> ```

A good reviewer doesn't only read. Put the change on a branch and **run it**. Save the diff as `pr_return.diff` in your repo, then:

```bash
git switch -c review/returns
git apply pr_return.diff
python server.py
```

Reading code shows you what it *says*. Running it with odd inputs shows you what it *does*. Save this as `pr_check.py`, and run it in a second terminal:

> [!example]- pr_check.py
> %% embed _tools/p3_labs/40_break/pr_check.py %%
> ```python
> """Lab 1: try the pull request the way a reviewer should: run it, and poke at the edges."""
> import json
> import urllib.error
> import urllib.request
>
> BASE = "http://127.0.0.1:8000"
>
>
> def call(method, path, body=None):
>     data = json.dumps(body).encode() if body is not None else None
>     request = urllib.request.Request(BASE + path, data=data, method=method,
>                                      headers={"Content-Type": "application/json"})
>     try:
>         with urllib.request.urlopen(request) as response:
>             return response.status, json.loads(response.read())
>     except urllib.error.HTTPError as error:
>         return error.code, json.loads(error.read())
>     except (ConnectionError, urllib.error.URLError) as error:
>         return "no reply", f"the server crashed on this request ({type(error).__name__})"
>
>
> status, loan = call("POST", "/borrow", {"book_id": 1, "member": "sam"})
> print("1. Sam borrows Dune:          ", status, loan)
> print("2. Sam returns it:            ", *call("POST", "/return", {"loan_id": loan["loan_id"]}))
> print("3. Sam returns it AGAIN:      ", *call("POST", "/return", {"loan_id": loan["loan_id"]}))
> print("4. Dune now:                  ", *call("GET", "/books/1"))
> print("5. Return a loan that is not: ", *call("POST", "/return", {"loan_id": 999}))
> ```

```text
1. Sam borrows Dune:           201 {'result': 'ok', 'loan_id': 1}
2. Sam returns it:             200 {'result': 'returned'}
3. Sam returns it AGAIN:       200 {'result': 'returned'}
4. Dune now:                   200 {'id': 1, 'title': 'Dune', 'copies': 3, 'available': 4, 'loans': 1}
5. Return a loan that is not:  no reply the server crashed on this request (RemoteDisconnected)
```

And in the server's terminal:

```text
    book_id = db.execute(f"SELECT book_id FROM loans WHERE id = {loan_id}").fetchone()[0]
TypeError: 'NoneType' object is not subscriptable
```

> [!bug] The "quick approve" would have shipped this
> - Returning twice makes **4 copies available** of a book the library owns 3 of.
> - The returned loan still counts as open (`"loans": 1`).
> - An unknown loan id **crashes** the request: `fetchone()` found nothing, so it returned `None`.
> - And the new query builds SQL with an f-string, the same pattern you'll attack in [[45 Security Fundamentals]].
>
> None of this is visible in a 20-line diff at a glance. Before you write your comments, learn how good reviewers think.

![[p3-review-edges.svg]]

## The Big Idea

A **code review** means another engineer reads your change before it joins the main code. It's like having a friend read your essay before you hand it in. They spot what you can no longer see.

**Why teams do it:**

| Benefit | Example |
|---|---|
| **Catches defects** | "This crashes on an empty list" |
| **Spreads knowledge** | Now two people understand the payment code |
| **Keeps things consistent** | "We have a helper for that" |
| **Teaches** | Juniors and seniors both learn |

```mermaid
flowchart LR
    A[Branch and commit] --> B[Open a pull request]
    B --> C[CI runs]
    C --> D[Reviewer reads and comments]
    D -->|Changes needed| E[Author updates]
    E --> C
    D -->|Approved| F[Merge]
```

You learned the mechanics in [[09 Git Basics#Pull Requests]]. Now let's do it well.

## Part 1 - Being a Good Author

### Keep It Small

![[pr-size.svg]]

Small changes get reviewed faster and better. As a rough guide, aim for **under about 300 lines**, with **one purpose**.

> [!tip] How to split up big work
> - Refactor in one pull request, and add the feature in the next.
> - Add the database change first, then the code that uses it.
> - Hide unfinished work behind a [[49 Continuous Integration and Delivery#Feature Flags|feature flag]], so you can merge in small pieces.

### Write a Helpful Description

Your description should answer: **what, why, and how do I check it?**

```markdown
## What
Add a password reset by email.

## Why
Support gets about 50 tickets a week from locked-out users.
Ticket: #482

## How
- Tokens are random, stored hashed, and expire after 1 hour.
- The endpoint always returns 200, so attackers can't check who has an account.

## Testing
- Unit tests for token expiry
- Manually tested on staging

## Notes for reviewers
Please look closely at `token_service.py`.
I wasn't sure about the 1-hour expiry. What do you think?
```

### Review Yourself First

Before asking anyone else, read your own diff on GitHub. You'll catch leftover `print` lines, debug code and typos. Then check that:

- [ ] Tests pass locally
- [ ] You've added tests for the new behaviour
- [ ] There are no unrelated changes
- [ ] Commit messages are clear
- [ ] The description explains why

### Receive Feedback Well

> [!important] A comment on your code isn't a comment on you
> Everybody's code gets comments, including the most senior engineers'. Assume good intent. If you disagree, explain why. If a comment thread goes back and forth more than twice, talk directly.

## Part 2 - Being a Good Reviewer

### What to Look For

![[review-pyramid.svg]]

Spend your energy at the bottom of this picture. Leave formatting to automated tools, like those in [[28 Clean Code#Let Tools Do the Boring Parts]].

### A Review Checklist

**Correctness**

- [ ] Does it do what the description says?
- [ ] What about empty input, zero, nulls, or very large values?
- [ ] What happens when a network or database call fails?
- [ ] Could two requests run this at once? See [[37 Concurrency and Parallelism#Race Conditions]].

**Security**

- [ ] Is input validated?
- [ ] Is every SQL query parameterized?
- [ ] Is access checked for **this** user and **this** item?
- [ ] Are any secrets, passwords or personal data in the code or logs?

**Design**

- [ ] Is this the right place for this code?
- [ ] Is it simpler than it could be, or is it over-built?
- [ ] Will it still work with 100 times the data? Watch for loops that run a query.

**Tests**

- [ ] Do the tests prove the behaviour, including failure cases?
- [ ] Would they fail if the code were wrong?

**Readability**

- [ ] Will someone new understand this in six months?

> [!example] Practice: review this code
> Try to find at least four problems before opening the answer.

```python
def get_user_orders(db, user_id, status):
    query = "SELECT * FROM orders WHERE user_id = " + str(user_id) + " AND status = '" + status + "'"
    orders = db.execute(query).fetchall()
    result = []
    for o in orders:
        items = db.execute("SELECT * FROM items WHERE order_id = " + str(o[0])).fetchall()
        result.append((o, items))
    return result
```

> [!example]- What a good reviewer would say
> 1. **Blocking, security:** `status` is added straight into the SQL, which allows [[46 OWASP Top 10#A05 Injection|SQL injection]]. Use `?` placeholders.
> 2. **Blocking, performance:** this runs one extra query per order, which is the **N+1 query problem**. Use a `JOIN`, or fetch all the items at once.
> 3. **Suggestion:** `SELECT *` fetches everything. Name the columns you need.
> 4. **Suggestion:** `o[0]` is unclear. Use a row with named columns.
> 5. **Question:** can a caller ask for another user's orders? Where's that checked?
> 6. **Question:** there's no limit. What if a user has 100,000 orders?

Here's the fixed version:

```python
import sqlite3

def get_user_orders(db, user_id, status, limit=100):
    return db.execute(
        """
        SELECT orders.id, orders.status, items.name
        FROM orders
        JOIN items ON items.order_id = orders.id
        WHERE orders.user_id = ? AND orders.status = ?
        LIMIT ?
        """,
        (user_id, status, limit),
    ).fetchall()

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, status TEXT);
    CREATE TABLE items (id INTEGER PRIMARY KEY, order_id INTEGER, name TEXT);
    INSERT INTO orders VALUES (1, 7, 'paid');
    INSERT INTO items VALUES (1, 1, 'Tea');
""")

print(get_user_orders(db, 7, "paid"))
print(get_user_orders(db, 7, "' OR '1'='1"))
```

Output:

```text
[(1, 'paid', 'Tea')]
[]
```

### How to Write Comments

Comment on the **code**, not the **person**. Explain **why**. Suggest a way forward.

| Unhelpful | Helpful |
|---|---|
| "This is wrong." | "This fails when `items` is empty, as `max()` raises an error. Could we return `None` in that case?" |
| "Why did you do it this way?" | "I'd expected a set here, for faster lookups. Is there a reason for the list?" |
| "Bad name." | "Could we name this `unpaid_orders`? `data` made me read the function twice." |
| "You forgot tests." | "Could we add a test for the expired-token case? That's the riskiest path." |

### Blockers and Nits

Say how serious each comment is, so that the author knows what really matters.

| Label | Meaning | Must it change? |
|---|---|---|
| **blocking:** | A bug, or a security or data problem | Yes |
| **suggestion:** | A real improvement | Author decides |
| **question:** | I want to understand | Answer it |
| **nit:** | Tiny and optional | No |
| **praise:** | This is great, and I learned from it | No, but do say it! |

```text
blocking: This query uses user input directly. Please use a placeholder.
nit: Could this be `is_active` for consistency?
praise: Great test coverage on the retry logic.
```

### Lab 2 - Fix It

*About 20 minutes.* First, the **review**. Write your comments on Alex's pull request, with a label on each. Then compare with ours.

> [!example]- Our review of pull request #2
> ```text
> praise: Returning loan_id from /borrow is a nice touch. Members need it to give a book back.
>
> blocking: Returning the same loan twice adds a second copy (I got available: 4 for a
> 3-copy book). Could we mark the loan as returned, and refuse a second return?
>
> blocking: POST /return with an unknown loan_id crashes the request (TypeError on
> fetchone()[0]). Could it reply 404 instead?
>
> blocking: The SELECT builds SQL with an f-string. Please use a ? placeholder, like borrow does.
>
> suggestion: GET /books/1 still counts returned loans ("loans": 1 after the return).
> Count only open loans?
>
> question: Could we add tests for these cases? Then nobody can bring them back by accident.
> ```
>
> Notice the tone: each comment says **what happened**, **how to see it**, and **a suggestion**. None of them says "you".

Now play Alex, and fix it. The loans table gets a `returned` column. `return_book` uses a placeholder, refuses unknown or already-returned loans, and marks the loan. The server replies 404 when there's nothing to return.

> [!example]- store.py after the fix (complete file)
> %% embed _tools/p3_labs/40/store.py %%
> ```python
> import sqlite3
> import threading
> import time
> from contextlib import contextmanager
>
>
> class Store:
>     def __init__(self, path="pagebound.db"):
>         self.path = path
>         self.borrow_lock = threading.Lock()
>
>     @contextmanager
>     def connect(self):
>         db = sqlite3.connect(self.path, timeout=30)
>         try:
>             with db:  # Save on success, undo on error
>                 yield db
>         finally:
>             db.close()
>
>     def reset_demo(self):
>         """Wipe everything and add fresh demo data."""
>         with self.connect() as db:
>             db.executescript("""
>                 DROP TABLE IF EXISTS books;
>                 DROP TABLE IF EXISTS loans;
>                 DROP TABLE IF EXISTS users;
>                 CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT, copies INTEGER, available INTEGER);
>                 CREATE TABLE loans (id INTEGER PRIMARY KEY, book_id INTEGER, member TEXT, returned INTEGER DEFAULT 0);
>                 CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, password TEXT, is_admin INTEGER);
>                 INSERT INTO books VALUES (1, 'Dune', 3, 3), (2, 'Emma', 5, 5);
>                 INSERT INTO users VALUES (1, 'admin', 'Tr0ub4dor&3', 1), (2, 'sam', 'pass123', 0);
>             """)
>
>     def get_book(self, book_id):
>         with self.connect() as db:
>             row = db.execute(
>                 "SELECT id, title, copies, available FROM books WHERE id = ?", (book_id,)
>             ).fetchone()
>             if row is None:
>                 return None
>             loans = db.execute(
>                 "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned = 0", (book_id,)
>             ).fetchone()[0]
>         return {"id": row[0], "title": row[1], "copies": row[2], "available": row[3], "loans": loans}
>
>     def borrow(self, book_id, member):
>         with self.borrow_lock:  # One borrower at a time
>             with self.connect() as db:
>                 row = db.execute("SELECT available FROM books WHERE id = ?", (book_id,)).fetchone()
>                 if row is None:
>                     return {"result": "no_such_book"}
>                 if row[0] < 1:
>                     return {"result": "none_left"}
>                 time.sleep(0.01)  # Pretend: check the member's fines, and so on
>                 db.execute("UPDATE books SET available = ? WHERE id = ?", (row[0] - 1, book_id))
>                 cursor = db.execute("INSERT INTO loans (book_id, member) VALUES (?, ?)", (book_id, member))
>                 return {"result": "ok", "loan_id": cursor.lastrowid}
>
>     def return_book(self, loan_id):
>         with self.connect() as db:
>             row = db.execute(
>                 "SELECT book_id FROM loans WHERE id = ? AND returned = 0", (loan_id,)
>             ).fetchone()
>             if row is None:
>                 return {"result": "no_such_loan"}  # unknown, or already returned
>             db.execute("UPDATE loans SET returned = 1 WHERE id = ?", (loan_id,))
>             db.execute("UPDATE books SET available = available + 1 WHERE id = ?", (row[0],))
>         return {"result": "returned"}
>
>     def search(self, text):
>         with self.connect() as db:
>             sql = f"SELECT id, title, available FROM books WHERE title LIKE '%{text}%'"
>             return [list(row) for row in db.execute(sql).fetchall()]
>
>     def login(self, name, password):
>         with self.connect() as db:
>             sql = f"SELECT id, name, is_admin FROM users WHERE name = '{name}' AND password = '{password}'"
>             row = db.execute(sql).fetchone()
>         if row is None:
>             return None
>         return {"id": row[0], "name": row[1], "is_admin": bool(row[2])}
> ```

> [!example]- server.py after the fix (complete file)
> %% embed _tools/p3_labs/40/server.py %%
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
>         url = urlparse(self.path)
>         stats.record(url.path, self.headers)
>         if url.path == "/search":
>             text = parse_qs(url.query).get("q", [""])[0]
>             self.reply(200, store.search(text))
>         elif url.path == "/stats":
>             self.reply(200, stats.top_pages())
>         elif url.path == "/health":
>             self.reply(200, {"status": "ok"})
>         elif url.path.startswith("/books/"):
>             book = store.get_book(int(url.path.split("/")[-1]))
>             self.reply(200 if book else 404, book or {"error": "not found"})
>         else:
>             self.reply(404, {"error": "not found"})
>
>     def do_POST(self):
>         size = int(self.headers.get("Content-Length", 0))
>         data = json.loads(self.rfile.read(size) or b"{}")
>         if self.path == "/borrow":
>             result = store.borrow(data["book_id"], data["member"])
>             status = {"ok": 201, "none_left": 409, "no_such_book": 404}[result["result"]]
>             self.reply(status, result)
>         elif self.path == "/return":
>             result = store.return_book(data["loan_id"])
>             self.reply(200 if result["result"] == "returned" else 404, result)
>         elif self.path == "/login":
>             user = store.login(data.get("name", ""), data.get("password", ""))
>             self.reply(200 if user else 401, user or {"error": "wrong name or password"})
>         else:
>             self.reply(404, {"error": "not found"})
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

And the tests the review asked for. They use a fresh database file in a temporary folder (`tmp_path`, a pytest feature), so they never touch your real data:

> %% embed _tools/p3_labs/40/test_return.py %%
> ```python
> """Tests for returning a book, against a real (temporary) database file."""
> import pytest
>
> from store import Store
>
>
> @pytest.fixture
> def store(tmp_path):
>     s = Store(str(tmp_path / "test.db"))
>     s.reset_demo()
>     return s
>
>
> def test_return_puts_the_copy_back(store):
>     loan = store.borrow(1, "sam")
>     assert store.return_book(loan["loan_id"]) == {"result": "returned"}
>     assert store.get_book(1)["available"] == 3
>
>
> def test_cannot_return_the_same_loan_twice(store):
>     loan = store.borrow(1, "sam")
>     store.return_book(loan["loan_id"])
>     assert store.return_book(loan["loan_id"]) == {"result": "no_such_loan"}
>     assert store.get_book(1)["available"] == 3
>
>
> def test_unknown_loan_is_refused(store):
>     assert store.return_book(999) == {"result": "no_such_loan"}
>
>
> def test_open_loans_count_drops_after_return(store):
>     loan = store.borrow(1, "sam")
>     store.return_book(loan["loan_id"])
>     assert store.get_book(1)["loans"] == 0
> ```

Restart the server and run `pr_check.py` again:

```text
1. Sam borrows Dune:           201 {'result': 'ok', 'loan_id': 1}
2. Sam returns it:             200 {'result': 'returned'}
3. Sam returns it AGAIN:       404 {'result': 'no_such_loan'}
4. Dune now:                   200 {'id': 1, 'title': 'Dune', 'copies': 3, 'available': 3, 'loans': 0}
5. Return a loan that is not:  404 {'result': 'no_such_loan'}
```

```bash
python -m pytest -q
```

```text
.............                                                            [100%]
13 passed in 0.79s
```

That's 5 fines tests, 4 reset-token tests and the 4 new ones. (`race_check.py` still passes too: run it with the server up.)

> [!success] Fixed, reviewed, and merged
> Commit the fix on the branch, push, and the reviewer approves. On GitHub, merge pull request #2 and delete the branch. Add to `LOG.md`:
>
> ```markdown
> ## 40 - A "quick" pull request would have created books from nothing
> - **What we caught:** double return made 4 of 3 copies; unknown loan crashed; f-string SQL.
> - **How:** ran the branch and tried the edges, not just read the diff.
> - **Fix:** returned column, placeholder, 404 for no such loan. 4 new tests (13 total).
> ```

> [!tip] Make reviews a rule, not a favour
> On GitHub, go to **Settings → Branches** and add a rule for `main`: *require a pull request* and *require 1 approval*. Then nobody can push straight to `main`, not even you. (This step happens on GitHub, so we couldn't run it here.)

### When Is It Good Enough?

Google's guide says to approve when a change **definitely improves the overall health of the code**, even if it isn't perfect. Don't hold changes back over personal taste.

> [!tip] Respond quickly
> Slow reviews hurt more than most code problems, as we saw in [[39 Software Development Lifecycle#Finding Your Bottleneck]]. Try to respond within one working day. A quick "I'll look at this tomorrow" also helps.

## Reviewing Unfamiliar Code

Don't begin at line 1 of the first file.

1. **Read the description.** What's the goal?
2. **Read the tests.** They show what it's meant to do.
3. **Find the entry point**, and follow the flow.
4. **Run it locally** if it's complicated.
5. **Ask questions.** "I don't understand this" is useful feedback, because the next reader won't either.

## Reviewing AI-Written Code

Generated code needs **at least** the same care. It can look tidy and confident, while calling functions that don't exist, missing edge cases or using insecure defaults. Whoever merges it is responsible for it. See [[Software Engineering Roadmap#AI-Assisted Software Engineering|AI-Assisted Software Engineering]].

## Common Mistakes

> [!warning] Watch out for these
> - Huge pull requests with many purposes
> - Empty descriptions
> - Arguing about style that a tool could decide
> - Approving without really reading: "looks good to me"
> - Holding up work for personal preferences
> - Personal or sarcastic comments
> - Leaving a pull request waiting for days

## Practice

**1. Improve this comment.** "This is really inefficient. Did you even think about performance?"

> [!example]- Answer to question 1
> "suggestion: this loop checks `x in my_list` for each order, which is O(n²). With 100,000 orders, it could take minutes. Would a set work here, to make it O(n)?"

**2. Label them.** Which label fits each comment?
- A password appears in a log message
- You prefer a slightly different variable name
- You've never seen this library before, and you're curious

> [!example]- Answer to question 2
> blocking, nit, question.

**3. Review this.** Find the bug.

```python
def average_rating(reviews):
    total = 0
    for review in reviews:
        total += review["stars"]
    return total / len(reviews)

print(average_rating([{"stars": 4}, {"stars": 5}]))
```

> [!example]- Answer to question 3
> It crashes with `ZeroDivisionError` on a product with no reviews. A helpful comment would be: "What should we show for a product with no reviews? This raises an error at the moment."

**4. Write a description.** Pick a recent change from your [[34 Phase 2 Final Project|Phase 2 project]], and write a full description: what, why, how and testing.

**5. Real practice.** Read the [Google Code Review Guide](https://google.github.io/eng-practices/review/). Then read pull requests on an open-source project that you use, and try to understand why reviewers said what they did.

## Can You Do This?

- [ ] Run a pull request locally and test its edges before approving
- [ ] Split a big change into small pull requests
- [ ] Write a description that answers what, why and how to check it
- [ ] Review your own code first
- [ ] Use the checklist to find real bugs
- [ ] Write kind, specific comments
- [ ] Label blockers, suggestions and nits
- [ ] Review unfamiliar code in a sensible order

## Summary

> [!success] Remember
> - **Small pull requests** get better reviews.
> - Focus on **correctness, security and design**. Automate style.
> - **Comment on the code, not the person.**
> - **Label** how serious each comment is.
> - The goal is **better code health**, not perfection.
> - **Run the change.** Odd inputs find what reading misses.

**Next:** [[41 Refactoring]] →
