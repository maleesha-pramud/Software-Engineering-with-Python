---
title: API Design
tags: [phase-3, design]
aliases: [REST API Design, Pagination, Idempotency, OpenAPI, Versioning]
---

# API Design

← [[43 Design Patterns]] · [[Phase 3 - Start Here|Home]] · **Next:** [[45 Security Fundamentals]] → · [[Software Engineering Roadmap#API Design|Roadmap card]]

> [!abstract] After this note, you can
> Design an API that others find easy to use, and keep improving it without breaking the people who depend on it. You'll also audit [[Pagebound - The Running Story|Pagebound]]'s API for the mobile team, add a **version 1** with pages and clear errors, and ship release **v0.3**.

> [!bug] Incident Card · Pagebound
> **Thursday, 14:00.** The mobile team is building a Pagebound app. Their list of complaints:
>
> - *"Search sent us 119 KB for one screen, and the phone froze."*
> - *"Search rows are lists like `[5, 'Dune (audiobook)', 2]`. What's the 2?"*
> - *"Errors come in two shapes, so we need two kinds of error handling."*
> - *"We forgot a field once, and the server just hung up on us."*
>
> **Your job:** check each complaint yourself, then fix the API without breaking anyone who uses it today.

## Lab 1 - Break It

*About 10 minutes.* `api_audit.py` looks at the API the way the mobile team does. First it imports the library's catalogue, 5,000 more books, straight into the database. Then it tries search, errors and a forgotten field.

> [!example]- api_audit.py
> %% embed _tools/p3_labs/44_break/api_audit.py %%
> ```python
> """Lab: look at Pagebound's API the way the mobile team does. Usage: python api_audit.py [v1]"""
> import json
> import sqlite3
> import sys
> import urllib.error
> import urllib.request
>
> BASE = "http://127.0.0.1:8000"
> V1 = "v1" in sys.argv
>
>
> def call(method, path, body=None):
>     data = json.dumps(body).encode() if body is not None else None
>     request = urllib.request.Request(BASE + path, data=data, method=method,
>                                      headers={"Content-Type": "application/json"})
>     try:
>         with urllib.request.urlopen(request) as response:
>             raw = response.read()
>             return response.status, json.loads(raw), len(raw)
>     except urllib.error.HTTPError as error:
>         raw = error.read()
>         return error.code, json.loads(raw), len(raw)
>     except (ConnectionError, urllib.error.URLError):
>         return "no reply", "the server crashed", 0
>
>
> # The library imports its catalogue: 5,000 more books
> with sqlite3.connect("pagebound.db") as db:
>     db.executemany("INSERT INTO books (title, copies, available) VALUES (?, 1, 1)",
>                    [(f"Book {n:04d}",) for n in range(1, 5001)])
>
> if V1:
>     status, body, size = call("GET", "/v1/books?q=Book&limit=20")
>     print(f"1. Search 'Book':      {status}, {len(body['items'])} of {body['total']} items, "
>           f"{size:,} bytes, next: {body['next']}")
>     print(f"2. One result:         {body['items'][0]}")
>     print(f"3. Unknown book:       {call('GET', '/v1/books/99999')[:2]}")
>     print(f"4. Borrow a magazine:  {call('POST', '/v1/loans', {'book_id': 4, 'member': 'sam'})[:2]}")
>     print(f"5. Forgot the member:  {call('POST', '/v1/loans', {'book_id': 1})[:2]}")
> else:
>     status, body, size = call("GET", "/search?q=Book")
>     print(f"1. Search 'Book':      {status}, {len(body)} items, {size:,} bytes")
>     print(f"2. One result:         {body[0]}")
>     print(f"3. Unknown book:       {call('GET', '/books/99999')[:2]}")
>     print(f"4. Borrow a magazine:  {call('POST', '/borrow', {'book_id': 4, 'member': 'sam'})[:2]}")
>     print(f"5. Forgot the member:  {call('POST', '/borrow', {'book_id': 1})[:2]}")
>     print(f"6. Wrong password:     {call('POST', '/login', {'name': 'sam', 'password': 'x'})[:2]}")
> ```

Start the server, then:

```bash
python api_audit.py
```

```text
1. Search 'Book':      200, 5001 items, 118,936 bytes
2. One result:         [5, 'Dune (audiobook)', 2]
3. Unknown book:       (404, {'error': 'not found'})
4. Borrow a magazine:  (409, {'result': 'not_for_loan'})
5. Forgot the member:  ('no reply', 'the server crashed')
6. Wrong password:     (401, {'error': 'wrong name or password'})
```

> [!bug] Every complaint is real
> - **No pages.** One search returns all 5,001 matches. ("Book" even matches "Dune (audio**book**)".) With 100,000 books, that's megabytes per screen.
> - **Lists, not objects.** The caller must know that position 2 means "available". Add a column, and every app breaks.
> - **Two error shapes:** `{"error": "..."}` and `{"result": "..."}`, and neither has a code a program can check.
> - **No validation.** A missing field raises `KeyError: 'member'` and the server hangs up, instead of saying what's wrong.
>
> We can't just change these routes: the website uses them today. Read on to see how APIs change safely.

## The Big Idea

An **API** is a promise between your software and someone else's. Once other people depend on it, changing it is like moving the buttons on a lift while people are inside. Code can be rewritten easily. A public API often can't.

**So design from the consumer's point of view:** how will this feel to the person calling it? You covered the basics in [[32 HTTP and HTTPS#JSON APIs and REST]].

## Good API Checklist

| Quality | Meaning |
|---|---|
| **Predictable** | If you learn one endpoint, you can guess the others |
| **Consistent** | The same names and formats everywhere |
| **Hard to misuse** | Mistakes give clear errors |
| **Documented** | Examples you can copy |
| **Stable** | It doesn't break without warning |

## Modelling Resources

Name things after **what they are**. Use plural nouns, and let the HTTP method be the verb.

| Bad | Good | Why |
|---|---|---|
| `GET /getBooks` | `GET /books` | The method is already the verb |
| `POST /books/delete/5` | `DELETE /books/5` | Use the right method |
| `GET /book_list` | `GET /books` | Consistent plural nouns |
| `GET /orders?userId=7` and `GET /invoices?user=7` | Use one name everywhere | Consistency |

**Nest only when it reads naturally, and only one level deep:**

```text
GET  /authors/7/books         the books by author 7
GET  /books/42                one book, using its own address
POST /orders/9/cancel         an action that isn't simple CRUD
```

## Errors People Can Use

An error should tell the caller **what went wrong, and what to do about it**. Use the right status code, and one consistent format.

```json
{
  "error": {
    "code": "validation_failed",
    "message": "Some fields are invalid.",
    "details": [
      {"field": "year", "problem": "must be a whole number"}
    ],
    "request_id": "req_8fa2"
  }
}
```

| Part | For |
|---|---|
| `code` | Programs. It never changes |
| `message` | People. It may change |
| `details` | Fixing the problem |
| `request_id` | Finding this in your logs |

```python
import json

def error_response(status, code, message, details=None):
    body = {"error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return status, json.dumps(body)

status, body = error_response(404, "book_not_found", "No book with id 42.")
print(status, body)
```

Output:

```text
404 {"error": {"code": "book_not_found", "message": "No book with id 42."}}
```

> [!warning] Don't leak internals
> Never return a stack trace or a raw database error. It helps attackers. Log the details on the server, and return a `request_id`.

## Pagination

Never return an unlimited list. One day, someone will have a million rows.

![[pagination.svg]]

**Offset pagination:** simple, but slow when deep, because the database must skip all those rows.

**Cursor pagination:** "give me the rows after this one". It stays fast, and stays correct when new rows arrive.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT)")
db.executemany("INSERT INTO books (title) VALUES (?)", [(f"Book {i}",) for i in range(1, 8)])

def list_books(after=0, limit=3):
    rows = db.execute(
        "SELECT id, title FROM books WHERE id > ? ORDER BY id LIMIT ?",
        (after, limit + 1),
    ).fetchall()
    has_more = len(rows) > limit
    rows = rows[:limit]
    return {
        "items": [title for _, title in rows],
        "next_cursor": rows[-1][0] if has_more else None,
    }

page = list_books()
print(page)
print(list_books(after=page["next_cursor"]))
print(list_books(after=6))
```

Output:

```text
{'items': ['Book 1', 'Book 2', 'Book 3'], 'next_cursor': 3}
{'items': ['Book 4', 'Book 5', 'Book 6'], 'next_cursor': 6}
{'items': ['Book 7'], 'next_cursor': None}
```

Fetching `limit + 1` rows is a neat trick for knowing whether there's another page. Always set a maximum limit too.

**Filtering and sorting** usually use the query string:

```text
GET /books?author=Asha&year=2024&sort=-created_at&limit=20
```

## Idempotency - Safe Retries

Networks fail. If a response gets lost, the client doesn't know whether the action happened. Retrying a payment could charge someone twice!

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: POST /payments, Idempotency-Key: abc123
    Note over S: Charges the card and saves the result under abc123
    S--xC: The response is lost
    C->>S: Retry with the same key, abc123
    Note over S: Key already seen, so no new charge
    S->>C: Returns the saved result
```

```python
import uuid

class PaymentService:
    def __init__(self):
        self.results = {}
        self.charges = 0

    def pay(self, key, amount):
        if key in self.results:
            return self.results[key]
        self.charges = self.charges + 1
        result = {"id": self.charges, "amount": amount}
        self.results[key] = result
        return result

service = PaymentService()
key = str(uuid.uuid4())

first = service.pay(key, 100)
retry = service.pay(key, 100)

print(first == retry)
print("Times charged:", service.charges)
```

Output:

```text
True
Times charged: 1
```

In real systems, store the keys in a database, with a unique constraint and an expiry.

## Changing an API Safely

![[breaking-changes.svg]]

> [!important] The golden rule
> **Add, don't change.** Clients should also ignore fields they don't recognise, so that new fields can't break them.

### Versioning

When a breaking change can't be avoided, add a new version.

| Approach | Example | Notes |
|---|---|---|
| **In the URL** | `/v2/books` | Simple and visible. The most common choice |
| **In a header** | `Accept: application/vnd.api.v2+json` | Tidy URLs, harder to try |
| **By date** | `Api-Version: 2026-01-15` | Used by Stripe, for example |

### Retiring Old Things

```mermaid
flowchart LR
    A[Add the new version] --> B[Announce the end date]
    B --> C[Add a warning header and contact heavy users]
    C --> D[Watch usage fall]
    D --> E[Remove it]
```

### Worked Example - Adding Without Breaking

Say you need to split `name` into `first_name` and `last_name`.

```python
def user_v1(user):
    return {"name": f"{user['first']} {user['last']}"}

def user_v1_extended(user):
    return {
        "name": f"{user['first']} {user['last']}",   # Old clients keep working
        "first_name": user["first"],                 # New clients use these
        "last_name": user["last"],
    }

user = {"first": "Sam", "last": "Perera"}
print(user_v1(user))
print(user_v1_extended(user))
```

Output:

```text
{'name': 'Sam Perera'}
{'name': 'Sam Perera', 'first_name': 'Sam', 'last_name': 'Perera'}
```

### Lab 2 - Fix It

*About 25 minutes.* Do exactly what the worked example says: **add** a version 1 next to the old routes, and leave the old ones alone. Version 1 gets:

![[p3-api-v1.svg]]

- **Pages:** `limit` (at most 100) and `offset`, plus `total` and a ready-made `next` link
- **Objects:** every item is `{"id", "title", "available", "kind"}`
- **One error shape:** `{"error": {"code": ..., "message": ...}}`, with a code for programs and a message for people
- **Validation:** a missing field is a `400` that names the field

The store gets one new method, which fetches one page with `LIMIT` and `OFFSET`:

> [!example]- store.py with find_books (complete file)
> %% embed _tools/p3_labs/44/store.py %%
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
>                 CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT, copies INTEGER, available INTEGER,
>                                     kind TEXT DEFAULT 'book');
>                 CREATE TABLE loans (id INTEGER PRIMARY KEY, book_id INTEGER, member TEXT, returned INTEGER DEFAULT 0,
>                                     due_on TEXT);
>                 CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, password TEXT, is_admin INTEGER);
>                 INSERT INTO books (id, title, copies, available, kind) VALUES
>                     (1, 'Dune', 3, 3, 'book'), (2, 'Emma', 5, 5, 'book'), (3, 'Dune (film)', 2, 2, 'dvd'),
>                     (4, 'National Geographic', 1, 1, 'magazine'), (5, 'Dune (audiobook)', 2, 2, 'audiobook');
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
>     def borrow(self, book_id, member, due_on=None):
>         with self.borrow_lock:  # One borrower at a time
>             with self.connect() as db:
>                 row = db.execute("SELECT available FROM books WHERE id = ?", (book_id,)).fetchone()
>                 if row is None:
>                     return {"result": "no_such_book"}
>                 if row[0] < 1:
>                     return {"result": "none_left"}
>                 time.sleep(0.01)  # Pretend: check the member's fines, and so on
>                 db.execute("UPDATE books SET available = ? WHERE id = ?", (row[0] - 1, book_id))
>                 cursor = db.execute(
>                     "INSERT INTO loans (book_id, member, due_on) VALUES (?, ?, ?)", (book_id, member, due_on)
>                 )
>                 return {"result": "ok", "loan_id": cursor.lastrowid, "due_on": due_on}
>
>     def book_kind(self, book_id):
>         with self.connect() as db:
>             row = db.execute("SELECT kind FROM books WHERE id = ?", (book_id,)).fetchone()
>         return row[0] if row else None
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
>     def find_books(self, text, limit, offset):
>         """One page of matching books, and how many match in total."""
>         with self.connect() as db:
>             pattern = f"%{text}%"
>             total = db.execute("SELECT COUNT(*) FROM books WHERE title LIKE ?", (pattern,)).fetchone()[0]
>             rows = db.execute(
>                 "SELECT id, title, available, kind FROM books WHERE title LIKE ? ORDER BY id LIMIT ? OFFSET ?",
>                 (pattern, limit, offset),
>             ).fetchall()
>         items = [{"id": r[0], "title": r[1], "available": r[2], "kind": r[3]} for r in rows]
>         return items, total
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

And `server.py` gets the version 1 routes: `GET /v1/books`, `GET /v1/books/<id>`, `POST /v1/loans` and `POST /v1/returns`.

> [!example]- server.py with version 1 (complete file)
> %% embed _tools/p3_labs/44/server.py %%
> ```python
> import json
> import os
> import sys
> from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
> from urllib.parse import parse_qs, urlencode, urlparse
>
> import audiobooks  # noqa: F401  (registers the audiobook kind)
> import stats
> from loans import LoanService
> from notifiers import EmailNotifier, LogNotifier
> from store import Store
>
> store = Store()
> # The environment picks the notifier: a real mail server in production, a log file on your laptop.
> notifier = EmailNotifier(os.environ["MAIL_HOST"]) if "MAIL_HOST" in os.environ else LogNotifier()
> loan_service = LoanService(store, notifier)
>
>
> # Each route is a small function: (query, body) -> (status, reply). Easy to read, easy to add.
> STATUS = {"ok": 201, "returned": 200, "none_left": 409, "no_such_book": 404, "no_such_loan": 404,
>           "not_for_loan": 409}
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
>     result = loan_service.borrow(body["book_id"], body["member"])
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
> # ---------- Version 1 of the API: one error shape, objects not lists, pages ----------
> MESSAGES = {"none_left": "No copies are free right now.", "no_such_book": "There is no such book.",
>             "no_such_loan": "There is no open loan with that id.",
>             "not_for_loan": "This item can't be borrowed."}
>
>
> def error(status, code, message):
>     return status, {"error": {"code": code, "message": message}}
>
>
> def require(body, *fields):
>     """Check the request has every field. Returns an error reply, or None."""
>     for field in fields:
>         if field not in body:
>             return error(400, "missing_field", f"'{field}' is required")
>     return None
>
>
> def v1_books(query, body):
>     try:
>         limit = min(int(query.get("limit", 20)), 100)  # never more than 100 per page
>         offset = max(int(query.get("offset", 0)), 0)
>     except ValueError:
>         return error(400, "bad_number", "limit and offset must be whole numbers")
>     text = query.get("q", "")
>     items, total = store.find_books(text, limit, offset)
>     more = offset + limit < total
>     next_page = f"/v1/books?{urlencode({'q': text, 'limit': limit, 'offset': offset + limit})}" if more else None
>     return 200, {"items": items, "total": total, "next": next_page}
>
>
> def v1_book(book_id):
>     book = store.get_book(book_id)
>     return (200, book) if book else error(404, "no_such_book", MESSAGES["no_such_book"])
>
>
> def v1_borrow(query, body):
>     problem = require(body, "book_id", "member")
>     if problem:
>         return problem
>     result = loan_service.borrow(body["book_id"], body["member"])
>     if result["result"] != "ok":
>         return error(STATUS[result["result"]], result["result"], MESSAGES[result["result"]])
>     return 201, {"loan_id": result["loan_id"], "due_on": result["due_on"]}
>
>
> def v1_return(query, body):
>     problem = require(body, "loan_id")
>     if problem:
>         return problem
>     result = store.return_book(body["loan_id"])
>     if result["result"] != "returned":
>         return error(404, result["result"], MESSAGES[result["result"]])
>     return 200, {"returned": True}
>
>
> ROUTES = {
>     ("GET", "/health"): health,
>     ("GET", "/stats"): show_stats,
>     ("GET", "/search"): search,
>     ("POST", "/borrow"): borrow,
>     ("POST", "/return"): return_book,
>     ("POST", "/login"): login,
>     ("GET", "/v1/books"): v1_books,
>     ("POST", "/v1/loans"): v1_borrow,
>     ("POST", "/v1/returns"): v1_return,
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
>         elif method == "GET" and url.path.startswith("/v1/books/"):
>             status, reply = v1_book(int(url.path.split("/")[-1]))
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

Run the audit against version 1:

```bash
python api_audit.py v1
```

```text
1. Search 'Book':      200, 20 of 5001 items, 1,400 bytes, next: /v1/books?q=Book&limit=20&offset=20
2. One result:         {'id': 5, 'title': 'Dune (audiobook)', 'available': 2, 'kind': 'audiobook'}
3. Unknown book:       (404, {'error': {'code': 'no_such_book', 'message': 'There is no such book.'}})
4. Borrow a magazine:  (409, {'error': {'code': 'not_for_loan', 'message': "This item can't be borrowed."}})
5. Forgot the member:  (400, {'error': {'code': 'missing_field', 'message': "'member' is required"}})
```

From 118,936 bytes to **1,400**. And did we break the old routes? Record a snapshot with the old server, then compare with the new one (see [[41 Refactoring]]):

```text
11 of 11 answers are the same
```

> [!tip] Offset or cursor?
> `offset` is simple, and fine for Pagebound's size. On very big or fast-changing tables, a **cursor** ("give me the books after id 5004") is faster and doesn't skip rows when new ones arrive, as the [[#Pagination]] section explains. The `next` link hides that choice from callers, so you can switch later without breaking them.

> [!success] Fixed, and proven
> Commit, and add to `LOG.md`:
>
> ```markdown
> ## 44 - The mobile app froze on search
> - **What broke:** search returned 5,001 rows (119 KB); lists not objects; 2 error shapes; a missing field crashed.
> - **Fix:** /v1 routes with limit/offset + next link, objects, one error shape with codes, 400 for missing fields.
> - **Proof:** 1,400 bytes per page; the old routes still answer the same (snapshot 11 of 11).
> ```

### Boss Check: Release v0.3

Part 3 is done. Email can fail without stopping loans (42), new kinds of item need no old code changed (43), and the API has a version and pages (44). Check both promises:

```bash
python -m pytest -q
python api_audit.py v1
```

```text
.....................                                                    [100%]
21 passed in 0.54s
```

`test_a_new_kind_needs_no_old_code_changed` passes, and the audit shows `20 of 5001 items` with a `next` link. Tag it:

```bash
git add .
git commit -m "API v1: pages, objects, one error shape"
git tag v0.3
git push --tags
```

## Contracts and OpenAPI

An **OpenAPI** file describes your API in a standard format. Tools can then produce documentation, client code and tests from it.

```yaml
openapi: 3.0.3
info:
  title: Library API
  version: 1.0.0
paths:
  /books/{id}:
    get:
      summary: Get one book
      parameters:
        - name: id
          in: path
          required: true
          schema:
            type: integer
      responses:
        "200":
          description: The book
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/Book"
        "404":
          description: No such book
components:
  schemas:
    Book:
      type: object
      required: [id, title]
      properties:
        id:
          type: integer
        title:
          type: string
```

**Design first:** write this file before the code, and share it for feedback. Changing a text file is much cheaper than changing shipped code. See the [OpenAPI guide](https://learn.openapis.org/). Frameworks like FastAPI can also generate it from your code.

## Choosing a Style

| | REST | GraphQL | gRPC |
|---|---|---|---|
| **Looks like** | URLs and JSON | One endpoint, clients ask for fields | Function calls with binary messages |
| **Best for** | Public APIs, simple resources | Many different clients and screens | Fast traffic between internal services |
| **Strength** | Simple, cacheable, universal | Client gets exactly what it needs | Speed, strict contracts |
| **Weakness** | Too much or too little data | Caching, and costly queries | Harder in browsers, and to debug |

```mermaid
flowchart TD
    A{Who's calling?} -->|Public or partners| B[REST]
    A -->|Many front ends with different needs| C[GraphQL]
    A -->|Your own services, needing speed| D[gRPC]
```

Default to REST, unless you have a clear reason not to. More detail is on the [[Software Engineering Roadmap#GraphQL|GraphQL]] and [[Software Engineering Roadmap#gRPC|gRPC]] cards.

## Library and SDK Design

The same ideas apply to any code other people call.

```python
# Hard to read: what does True mean?
def send_bad(to, text, flag1, flag2):
    return (to, text, flag1, flag2)

# Clear: names at the call site, and safe defaults
def send(to, text, *, urgent=False, retries=3):
    return {"to": to, "urgent": urgent, "retries": retries}

print(send("a@example.com", "hi", urgent=True))
```

Output:

```text
{'to': 'a@example.com', 'urgent': True, 'retries': 3}
```

The `*` forces callers to write the names. Offer simple defaults for common cases, and options for the rest.

## Common Mistakes

> [!warning] Watch out for these
> - Returning 200 with an error inside the body
> - No pagination on lists
> - Renaming a field because it "reads better", and breaking clients
> - Inconsistent names: `userId`, `user_id` and `uid`
> - Returning internal database fields or stack traces
> - No safe way to retry an action

## Practice

**1. Fix these endpoints.**
- `POST /deleteUser?id=5`
- `GET /getAllOrders`
- `GET /Users/5/Orders/9/Items/3/Reviews`

> [!example]- Answer to question 1
> - `DELETE /users/5`
> - `GET /orders`, with pagination
> - `GET /items/3/reviews`. Each item has its own address, so you don't need the deep path.

**2. Safe or breaking?**
- Add an optional `?sort=` parameter
- Change `price` from a number to a string
- Remove the `nickname` field
- Add a new `currency` field to a response

> [!example]- Answer to question 2
> Safe, breaking, breaking, safe.

**3. Design.** Design the errors for `POST /books` when the title is missing.

> [!example]- Answer to question 3
> Status **400**, with a body like this:
> ```json
> {"error": {"code": "validation_failed", "message": "Some fields are invalid.",
>   "details": [{"field": "title", "problem": "is required"}]}}
> ```

**4. Add idempotency.** Why doesn't `DELETE /books/5` need an idempotency key, while `POST /payments` does?

> [!example]- Answer to question 4
> Deleting something twice has the same end result, so DELETE is already idempotent. Each POST creates a new payment, so the server needs a key to recognise a retry.

**5. Roadmap exercise.** Write an OpenAPI file first for your [[34 Phase 2 Final Project|library API]]. Get feedback, implement it, then add a new feature with no breaking change.

## Can You Do This?

- [ ] Add a new API version next to the old one, and prove the old one didn't change
- [ ] Design clear resource URLs
- [ ] Write a consistent error format
- [ ] Add cursor pagination
- [ ] Make a POST safe to retry
- [ ] Tell a safe change from a breaking one
- [ ] Add a feature without breaking clients
- [ ] Write a small OpenAPI file
- [ ] Choose between REST, GraphQL and gRPC

## Summary

> [!success] Remember
> - An API is a **promise**. Design it for the caller.
> - **Paginate everything.** Prefer cursors at scale.
> - **Idempotency keys** make retries safe.
> - **Add, don't change.** Version only when you must.

**Next:** [[45 Security Fundamentals]] →
