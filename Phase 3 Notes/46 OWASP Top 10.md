---
title: OWASP Top 10
tags: [phase-3, security]
aliases: [OWASP, SQL Injection, XSS, Broken Access Control, Web Security]
---

# OWASP Top 10

← [[45 Security Fundamentals]] · [[Phase 3 - Start Here|Home]] · **Next:** [[47 Integration Testing]] → · [[Software Engineering Roadmap#OWASP Top 10|Roadmap card]]

> [!abstract] After this note, you can
> Recognise the ten leading web security risks, and prevent each one in your own code. You'll also find two holes in [[Pagebound - The Running Story|Pagebound]], a "My loans" screen that shows anyone's loans and passwords stored as typed, and close both.

> [!bug] Incident Card · Pagebound
> **Monday, 09:30.** An email from a member, Alex: *"My little brother typed my name into the 'My loans' link of the new phone app, and saw all my books. He wasn't even logged in. Can anyone do that?"*
>
> Ten minutes later, a second worry: the old laptop that held last month's database backup is missing.
>
> **Your job:** find out who can see Alex's loans, and what a thief could read in that backup. Then fix both.

## Lab 1 - Break It

*About 10 minutes.* The phone app's "My loans" screen calls `GET /v1/members/<name>/loans`. The store got a `member_loans()` method and a third member, alex (password `alex2009`). The server got one new route:

```python
def v1_member_loans(member):
    """A member's open loans. (The phone app shows them on the 'My loans' screen.)"""
    return 200, {"items": store.member_loans(member)}
```

and, in `route()`, one new branch next to the `/v1/books/` one:

```python
        elif method == "GET" and url.path.startswith("/v1/members/") and url.path.endswith("/loans"):
            status, reply = v1_member_loans(url.path.split("/")[3])
```

> [!example]- store.py with member_loans() and alex (complete file)
> %% embed _tools/p3_labs/46_break/store.py %%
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
>                 INSERT INTO users VALUES (1, 'admin', 'Tr0ub4dor&3', 1), (2, 'sam', 'pass123', 0),
>                                          (3, 'alex', 'alex2009', 0);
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
>     def member_loans(self, member):
>         """The open loans of one member."""
>         with self.connect() as db:
>             rows = db.execute(
>                 "SELECT loans.id, books.title, loans.due_on FROM loans JOIN books ON books.id = loans.book_id"
>                 " WHERE loans.member = ? AND loans.returned = 0 ORDER BY loans.id", (member,)
>             ).fetchall()
>         return [{"loan_id": r[0], "title": r[1], "due_on": r[2]} for r in rows]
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
>             sql = "SELECT id, title, available FROM books WHERE title LIKE ?"
>             return [list(row) for row in db.execute(sql, (f"%{text}%",)).fetchall()]
>
>     def login(self, name, password):
>         with self.connect() as db:
>             sql = "SELECT id, name, is_admin FROM users WHERE name = ? AND password = ?"
>             row = db.execute(sql, (name, password)).fetchone()
>         if row is None:
>             return None
>         return {"id": row[0], "name": row[1], "is_admin": bool(row[2])}
> ```

Now test it the way an attacker would. `owasp_check.py` lets Alex borrow a book, asks who can see it, then opens the database file the way a thief with the backup would:

> [!example]- owasp_check.py
> %% embed _tools/p3_labs/46_break/owasp_check.py %%
> ```python
> """Lab: test Pagebound's 'My loans' screen like an attacker would. Usage: python owasp_check.py
> Start the server first. Only ever run checks like this against your own app.
> """
> import json
> import sqlite3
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
>             return response.status, json.loads(response.read())
>     except urllib.error.HTTPError as error:
>         return error.code, json.loads(error.read())
>
>
> def log_in(name, password):
>     status, reply = call("POST", "/v1/sessions", {"name": name, "password": password})
>     return reply.get("token") if status == 201 else None
>
>
> def show(label, allowed, status, reply):
>     items = reply.get("items")
>     if items is not None:
>         seen = ", ".join(i["title"] for i in items) or "(no loans)"
>     else:
>         seen = reply["error"]["code"] if isinstance(reply.get("error"), dict) else json.dumps(reply)
>     verdict = "LEAK" if items and not allowed else "ok"
>     print(f"{label:<32} {status}  {seen:<16} {verdict}")
>
>
> call("POST", "/v1/loans", {"book_id": 2, "member": "alex"})  # Alex borrows Emma
> print("Alex has borrowed 'Emma'. Who can see that?\n")
> show("1. Nobody logged in:", False, *call("GET", "/v1/members/alex/loans"))
> sam = log_in("sam", "pass123")
> show("2. Sam, logged in:" if sam else "2. Sam (no way to log in yet):", False,
>      *call("GET", "/v1/members/alex/loans", token=sam))
> alex = log_in("alex", "alex2009")
> show("3. Alex, about alex:" if alex else "3. Alex (no way to log in yet):", bool(alex),
>      *call("GET", "/v1/members/alex/loans", token=alex))
>
> print("\nSomeone copies pagebound.db (an old backup, a lost laptop). The users table:")
> with sqlite3.connect("pagebound.db") as db:
>     for _, name, password, _ in db.execute("SELECT * FROM users"):
>         readable = "scrypt$" not in password
>         print(f"   {name:<6} {password[:40] + ('...' if len(password) > 40 else ''):<44} "
>               f"{'READABLE' if readable else 'hashed'}")
> ```

Start the server, then:

```bash
python owasp_check.py
```

```text
Alex has borrowed 'Emma'. Who can see that?

1. Nobody logged in:             200  Emma             LEAK
2. Sam (no way to log in yet):   200  Emma             LEAK
3. Alex (no way to log in yet):  200  Emma             LEAK

Someone copies pagebound.db (an old backup, a lost laptop). The users table:
   admin  Tr0ub4dor&3                                  READABLE
   sam    pass123                                      READABLE
   alex   alex2009                                     READABLE
```

> [!bug] Two holes
> - **Anyone can see anyone's loans.** The route never asks *"who are you?"* or *"are you allowed?"*. Change the name in the URL, and you see someone else's data. That's an **IDOR**, the most common form of OWASP's number one risk.
> - **Passwords are stored as they were typed.** Whoever has the backup can log in as anyone, the admin included. And people reuse passwords, so `alex2009` may also open Alex's email.
>
> Both are on the list below: **A01** and **A04**. Read those two sections, then fix them in Lab 2.


## The Big Idea

**OWASP** is a non-profit organization for software security. Its [Top 10](https://top10.owasp.org/2025/) lists the most critical risks for web applications. Engineers everywhere use it as a shared baseline, and this note follows the 2025 edition.

> [!danger] Practice legally
> The examples here are for defending your own code. Practice attacks only on systems built for it, such as [PortSwigger's labs](https://portswigger.net/web-security) and [OWASP Juice Shop](https://owasp.org/www-project-juice-shop/).

| # | Risk | In one line |
|---|---|---|
| A01 | Broken Access Control | Users reach things that aren't theirs |
| A02 | Security Misconfiguration | Unsafe settings and defaults |
| A03 | Software Supply Chain Failures | Dangerous dependencies and build tools |
| A04 | Cryptographic Failures | Data poorly protected |
| A05 | Injection | Input treated as a command |
| A06 | Insecure Design | The design itself is flawed |
| A07 | Authentication Failures | Login can be beaten |
| A08 | Software or Data Integrity Failures | Trusting unverified code or data |
| A09 | Security Logging and Alerting Failures | Attacks go unnoticed |
| A10 | Mishandling of Exceptional Conditions | Errors leave the system unsafe |

## A01 Broken Access Control

![[broken-access.svg]]

The app knows who you are, but doesn't check **what you may do**. This is the number one risk. The most common form is called **IDOR** (Insecure Direct Object Reference): changing an ID in a URL to see someone else's data.

```python
INVOICES = {
    7: {"owner": "sam", "total": 100},
    8: {"owner": "priya", "total": 900},
}

def get_invoice_bad(user, invoice_id):
    return INVOICES[invoice_id]

def get_invoice_good(user, invoice_id):
    invoice = INVOICES.get(invoice_id)
    if invoice is None or invoice["owner"] != user:
        return None          # Looks just like "not found"
    return invoice

print(get_invoice_bad("sam", 8))
print(get_invoice_good("sam", 8))
print(get_invoice_good("sam", 7))
```

Output:

```text
{'owner': 'priya', 'total': 900}
None
{'owner': 'sam', 'total': 100}
```

**Prevent it:**

- [ ] Check ownership on **every** request, on the server
- [ ] Deny by default
- [ ] Filter in the query: `WHERE id = ? AND owner_id = ?`
- [ ] Write tests where one user tries to reach another's data

### SSRF - Making Your Server Fetch for an Attacker

**Server-Side Request Forgery** means tricking your server into calling a URL the attacker chooses, often an internal one. The 2025 edition groups it with access control.

```python
import ipaddress
from urllib.parse import urlparse

ALLOWED_HOSTS = {"images.example.com"}

def is_safe_url(url):
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname in ALLOWED_HOSTS

print(is_safe_url("https://images.example.com/cat.png"))
print(is_safe_url("http://169.254.169.254/latest/meta-data/"))
print(ipaddress.ip_address("169.254.169.254").is_link_local)
```

Output:

```text
True
False
True
```

That address is the cloud "metadata service", which can reveal credentials. Use an allow-list.

## A02 Security Misconfiguration

Good code can still be unsafe if it's set up badly.

| Mistake | Fix |
|---|---|
| Debug mode left on in production | Turn it off with configuration |
| Default passwords left in place | Change them at setup |
| Detailed errors shown to users | Log them, and show a generic message |
| Open cloud storage buckets | Block public access by default |
| Missing security headers | Set them at the server or proxy |
| Sample apps and unused features left on | Remove them |

```python
SECURITY_HEADERS = {
    "Strict-Transport-Security": "max-age=31536000",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'self'",
    "X-Frame-Options": "DENY",
}

def check_settings(settings):
    problems = []
    if settings.get("debug"):
        problems.append("debug must be off")
    if settings.get("admin_password") in ("admin", "password", ""):
        problems.append("change the default admin password")
    return problems

print(check_settings({"debug": True, "admin_password": "admin"}))
print(len(SECURITY_HEADERS))
```

Output:

```text
['debug must be off', 'change the default admin password']
4
```

## A03 Software Supply Chain Failures

Most of your app is code you didn't write. An attacker who poisons a popular package reaches thousands of apps at once.

```mermaid
flowchart LR
    A[Attacker poisons a package] --> B[Your dependency]
    B --> C[Your build]
    C --> D[Your users]
```

**Prevent it:**

- [ ] Use a **lockfile**, and pin exact versions
- [ ] Scan dependencies: `pip-audit`, `npm audit` or GitHub Dependabot
- [ ] Remove packages you don't use
- [ ] Watch for **typosquatting**, as in `reqeusts` instead of `requests`
- [ ] Lock down CI, as in [[49 Continuous Integration and Delivery#Hardening the Pipeline]]

```bash
python -m pip install pip-audit
pip-audit
```

## A04 Cryptographic Failures

Sensitive data must be protected, in transit and at rest.

**Passwords in particular:**

![[password-storage.svg]]

```python
import hashlib
import hmac
import os

def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt, digest

def check_password(password, salt, digest):
    attempt = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return hmac.compare_digest(attempt, digest)

salt, digest = hash_password("correct horse")
print(check_password("correct horse", salt, digest))
print(check_password("wrong guess", salt, digest))

other_salt, other_digest = hash_password("correct horse")
print(digest == other_digest)
```

Output:

```text
True
False
False
```

The same password gives different results, thanks to the **salt**. So an attacker can't use a pre-built table to crack them all at once. In real projects, prefer a maintained library, such as `argon2-cffi`.

**Prevent it:**

- [ ] Use HTTPS everywhere
- [ ] Hash passwords with Argon2, scrypt or bcrypt. Never MD5 or SHA-1
- [ ] Use `secrets` for tokens, not `random`
- [ ] Don't store what you don't need, especially card numbers

```python
import secrets

token = secrets.token_urlsafe(32)
print(len(token) > 40)
```

Output:

```text
True
```

### Lab 2 - Fix It

![[p3-access-checks.svg]]

*About 25 minutes.* Two fixes, one from each section above: **check who is asking** (A01), and **hash the passwords** (A04). Both use only Python's standard library.

**Step 1: passwords and sessions.** Two new words first:
- **Authentication** answers *"who are you?"* (logging in). **Authorization** answers *"are you allowed?"* (checking ownership).
- A **session token** is a long random string the server hands out at login. The phone sends it back with every request, in a header: `Authorization: Bearer <token>`. That's how the server knows who is asking, without asking for the password each time.

`auth.py` holds both ideas:

> [!example]- auth.py (new)
> %% embed _tools/p3_labs/46/auth.py %%
> ```python
> """Passwords and sessions, done the boring, safe way, with the standard library only."""
> import hashlib
> import hmac
> import secrets
>
>
> def hash_password(password, salt=None):
>     """Turn a password into 'scrypt$salt$hash'. Slow on purpose; a new random salt each time."""
>     salt = salt or secrets.token_bytes(16)
>     digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
>     return f"scrypt${salt.hex()}${digest.hex()}"
>
>
> def check_password(password, stored):
>     """Hash the attempt with the same salt, and compare in constant time."""
>     _, salt, _ = stored.split("$")
>     return hmac.compare_digest(hash_password(password, bytes.fromhex(salt)), stored)
>
>
> class Sessions:
>     """Who is logged in. A token is a long random string, handed out at login."""
>
>     def __init__(self):
>         self.users = {}  # token -> user
>
>     def start(self, user):
>         token = secrets.token_urlsafe(32)
>         self.users[token] = user
>         return token
>
>     def user_for(self, header):
>         """The user behind an 'Authorization: Bearer <token>' header, or None."""
>         if not header or not header.startswith("Bearer "):
>             return None
>         return self.users.get(header.removeprefix("Bearer "))
> ```

**Step 2: store hashes, not passwords.** In `store.py`, the column becomes `password_hash`, `reset_demo` hashes each demo password, and `login` checks the hash:

```python
    def login(self, name, password):
        with self.connect() as db:
            sql = "SELECT id, name, is_admin, password_hash FROM users WHERE name = ?"
            row = db.execute(sql, (name,)).fetchone()
        if row is None or not check_password(password, row[3]):
            return None  # Same answer for "no such user" and "wrong password"
```

> [!example]- store.py with hashed passwords (complete file)
> %% embed _tools/p3_labs/46/store.py %%
> ```python
> import sqlite3
> import threading
> import time
> from contextlib import contextmanager
>
> from auth import check_password, hash_password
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
>                 CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, password_hash TEXT, is_admin INTEGER);
>                 INSERT INTO books (id, title, copies, available, kind) VALUES
>                     (1, 'Dune', 3, 3, 'book'), (2, 'Emma', 5, 5, 'book'), (3, 'Dune (film)', 2, 2, 'dvd'),
>                     (4, 'National Geographic', 1, 1, 'magazine'), (5, 'Dune (audiobook)', 2, 2, 'audiobook');
>             """)
>             users = [(1, "admin", "Tr0ub4dor&3", 1), (2, "sam", "pass123", 0), (3, "alex", "alex2009", 0)]
>             db.executemany("INSERT INTO users VALUES (?, ?, ?, ?)",
>                            [(i, name, hash_password(pw), admin) for i, name, pw, admin in users])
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
>     def member_loans(self, member):
>         """The open loans of one member."""
>         with self.connect() as db:
>             rows = db.execute(
>                 "SELECT loans.id, books.title, loans.due_on FROM loans JOIN books ON books.id = loans.book_id"
>                 " WHERE loans.member = ? AND loans.returned = 0 ORDER BY loans.id", (member,)
>             ).fetchall()
>         return [{"loan_id": r[0], "title": r[1], "due_on": r[2]} for r in rows]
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
>             sql = "SELECT id, title, available FROM books WHERE title LIKE ?"
>             return [list(row) for row in db.execute(sql, (f"%{text}%",)).fetchall()]
>
>     def login(self, name, password):
>         with self.connect() as db:
>             sql = "SELECT id, name, is_admin, password_hash FROM users WHERE name = ?"
>             row = db.execute(sql, (name,)).fetchone()
>         if row is None or not check_password(password, row[3]):
>             return None  # Same answer for "no such user" and "wrong password"
>         return {"id": row[0], "name": row[1], "is_admin": bool(row[2])}
> ```

**Step 3: log in, and check every request.** In `server.py`, create `sessions = Sessions()` next to the store, add a login route, `("POST", "/v1/sessions"): v1_login`, and put both checks in the loans route:

```python
def v1_login(query, body):
    problem = require(body, "name", "password")
    if problem:
        return problem
    user = store.login(body["name"], body["password"])
    if not user:
        return error(401, "wrong_login", "Wrong name or password.")
    return 201, {"token": sessions.start(user), "user": user}


def v1_member_loans(member, auth_header):
    """A member's open loans: only for that member, or an admin."""
    user = sessions.user_for(auth_header)
    if user is None:
        return error(401, "not_logged_in", "Log in first.")  # Who are you?
    if user["name"] != member and not user["is_admin"]:
        return error(403, "not_yours", "You can only see your own loans.")  # Are you allowed?
    return 200, {"items": store.member_loans(member)}
```

In `route()`, pass the header along: `v1_member_loans(url.path.split("/")[3], self.headers.get("Authorization"))`. The old `/login` route stays exactly as it was, so nobody who uses it breaks ([[44 API Design#Changing an API Safely|why]]).

Restart the server and attack again:

```text
Alex has borrowed 'Emma'. Who can see that?

1. Nobody logged in:             401  not_logged_in    ok
2. Sam, logged in:               403  not_yours        ok
3. Alex, about alex:             200  Emma             ok

Someone copies pagebound.db (an old backup, a lost laptop). The users table:
   admin  scrypt$365d531902da1118abe4248516150a96$...  hashed
   sam    scrypt$8eb28b6b3821c4775340750e99f6f45e$...  hashed
   alex   scrypt$e58b44efbe826f3512fb8b1e3b16d271$...  hashed
```

**401** means *"I don't know who you are"*. **403** means *"I know who you are, and the answer is no"*. Alex still sees Alex's own loans. The backup now holds only salted hashes, and your salts will be different. The snapshot from [[41 Refactoring]] still says 11 of 11: the old routes didn't change.

Why is scrypt better than a quick hash like SHA-256? On a laptop, one scrypt hash took **37 ms**. One SHA-256 took **0.37 µs**, 100,000 times faster. For you, 37 ms once per login is nothing. For a thief guessing passwords, it means about 27 guesses a second instead of 2.7 million.

Now the tests. Each one states a security promise:

> [!example]- test_auth.py (new)
> %% embed _tools/p3_labs/46/test_auth.py %%
> ```python
> import sqlite3
>
> import pytest
>
> from auth import Sessions, check_password, hash_password
> from store import Store
>
>
> @pytest.fixture
> def store(tmp_path):
>     store = Store(str(tmp_path / "test.db"))
>     store.reset_demo()
>     return store
>
>
> def test_the_database_never_holds_a_readable_password(store):
>     with sqlite3.connect(store.path) as db:
>         stored = [row[0] for row in db.execute("SELECT password_hash FROM users")]
>     assert "pass123" not in " ".join(stored)
>     assert all(value.startswith("scrypt$") for value in stored)
>
>
> def test_same_password_gives_a_different_hash_each_time():
>     assert hash_password("pass123") != hash_password("pass123")  # thanks to the salt
>
>
> def test_check_password():
>     stored = hash_password("pass123")
>     assert check_password("pass123", stored)
>     assert not check_password("pass124", stored)
>
>
> def test_login_still_works_and_refuses_a_wrong_password(store):
>     assert store.login("sam", "pass123") == {"id": 2, "name": "sam", "is_admin": False}
>     assert store.login("sam", "wrong") is None
>     assert store.login("nobody", "pass123") is None
>
>
> def test_a_token_means_a_user_and_a_made_up_one_means_nobody():
>     sessions = Sessions()
>     token = sessions.start({"name": "sam"})
>     assert sessions.user_for(f"Bearer {token}") == {"name": "sam"}
>     assert sessions.user_for("Bearer made-up") is None
>     assert sessions.user_for(None) is None
> ```

```bash
python -m pytest -q
```

```text
..........................                                               [100%]
26 passed in 2.49s
```

About 2 seconds slower than before. That's scrypt being slow on purpose, every time a test resets the demo data.

> [!success] Fixed, and proven
> Commit, and add to `LOG.md`:
>
> ```markdown
> ## 46 - Anyone could see anyone's loans
> - **What broke:** GET /v1/members/<name>/loans answered everyone, logged in or not.
>   A copy of the database showed every password.
> - **Why:** the route never checked who was asking (A01, an IDOR). Passwords were stored as typed (A04).
> - **Fix:** login hands out a random session token. The route answers 401 without one, and 403
>   for someone else's loans. Passwords are salted scrypt hashes. 5 new tests (26 total).
> ```

> [!warning] Still not done
> Tokens live in the server's memory, so a restart logs everyone out. Borrowing doesn't need a login yet, so anyone can borrow *as* anyone (Practice question 5). And without HTTPS, tokens travel in plain text. Real apps fix all three, usually with a well-tested library instead of hand-written code.

## A05 Injection

![[sql-injection.svg]]

**Injection** happens when untrusted data is treated as a command.

### SQL Injection

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE users (name TEXT, secret TEXT)")
db.execute("INSERT INTO users VALUES ('Sam', 'sam-secret'), ('Priya', 'priya-secret')")

attack = "' OR '1'='1"

bad_query = f"SELECT secret FROM users WHERE name = '{attack}'"
print(db.execute(bad_query).fetchall())

safe = db.execute("SELECT secret FROM users WHERE name = ?", (attack,)).fetchall()
print(safe)
```

Output:

```text
[('sam-secret',), ('priya-secret',)]
[]
```

### Cross-Site Scripting (XSS)

An attacker gets their script to run in other users' browsers, where it can steal data or act as them. **Prevent it by escaping output** so that it displays as text. Modern frameworks do this by default.

```mermaid
sequenceDiagram
    participant A as Attacker
    participant S as Site
    participant V as Victim
    A->>S: Posts a comment containing a script
    V->>S: Opens the page
    S->>V: Page includes the script
    Note over V: The browser runs it as if it came from the site
```

```python
import html

comment = "<script>steal(document.cookie)</script>"

print(f"<p>{comment}</p>")
print(f"<p>{html.escape(comment)}</p>")
```

Output:

```text
<p><script>steal(document.cookie)</script></p>
<p>&lt;script&gt;steal(document.cookie)&lt;/script&gt;</p>
```

### Command Injection

```python
import subprocess
import sys

filename = "notes.txt; rm -rf /"

# Dangerous: subprocess.run(f"cat {filename}", shell=True)
# Safe: a list has no shell to interpret the semicolon
result = subprocess.run([sys.executable, "-c", "import sys; print(sys.argv[1])", filename], capture_output=True, text=True)
print(result.stdout.strip())
```

Output:

```text
notes.txt; rm -rf /
```

**Prevent all of these with one rule:** keep data separate from commands. Use placeholders, escaping and argument lists, and validate input with allow-lists.

### Cross-Site Request Forgery (CSRF)

A related attack: a malicious site makes your browser send a request to another site where you're logged in. **Prevent it** with `SameSite` cookies and anti-CSRF tokens. See the [[Software Engineering Roadmap#CSRF|CSRF card]].

## A06 Insecure Design

Here, the code does what was asked, but what was asked is unsafe. No amount of careful coding fixes a flawed design.

> [!example] Examples of flawed designs
> - Password recovery by "What's your favourite colour?"
> - A coupon that can be used without limit
> - A cinema that lets anyone hold all seats for free, with no time limit

**Prevent it** with [[45 Security Fundamentals#Threat Modelling|threat modelling]], and by asking "how could this be abused?" while still designing. Add limits as a matter of routine.

```python
import time
from collections import defaultdict

class RateLimiter:
    def __init__(self, limit, seconds):
        self.limit = limit
        self.seconds = seconds
        self.attempts = defaultdict(list)

    def allow(self, key):
        now = time.monotonic()
        recent = [t for t in self.attempts[key] if now - t < self.seconds]
        self.attempts[key] = recent
        if len(recent) >= self.limit:
            return False
        recent.append(now)
        return True

limiter = RateLimiter(limit=3, seconds=60)
print([limiter.allow("sam") for _ in range(4)])
```

Output:

```text
[True, True, True, False]
```

## A07 Authentication Failures

Weaknesses in login let attackers take over accounts. **Credential stuffing** is the commonest: trying passwords leaked from other sites.

| Weakness | Fix |
|---|---|
| No limit on login attempts | Rate limiting and slowdowns |
| Weak passwords allowed | Check against lists of breached passwords |
| No second factor | Offer multi-factor login or passkeys |
| Different errors reveal who has an account | One message for all failures |
| Tokens that never expire | Short lifetimes, and rotation |

```python
USERS = {"sam": "hash-of-password"}

def login(name, password_hash):
    if USERS.get(name) != password_hash:
        return "Wrong username or password"
    return "Welcome"

print(login("nobody", "x"))
print(login("sam", "x"))
```

Output:

```text
Wrong username or password
Wrong username or password
```

Both failures look the same, so attackers can't use this to find out who has an account. There's more on the [[Software Engineering Roadmap#Authentication Security|Authentication Security card]].

## A08 Software or Data Integrity Failures

This means trusting code or data without checking that it's genuine. Examples are auto-updates with no signature, or a webhook that anyone can fake.

**Check integrity with a signature.** Here, a shared secret proves that a message really came from your payment provider, and wasn't changed.

```python
import hashlib
import hmac

SECRET = b"shared-secret-from-settings"

def sign(body):
    return hmac.new(SECRET, body, hashlib.sha256).hexdigest()

def verify(body, signature):
    return hmac.compare_digest(sign(body), signature)

message = b'{"order": 42, "paid": true}'
signature = sign(message)

print(verify(message, signature))
print(verify(b'{"order": 42, "paid": false}', signature))
```

Output:

```text
True
False
```

**Also:** don't load untrusted data with `pickle`, because doing so can run code. Use JSON.

## A09 Security Logging and Alerting Failures

If nobody notices an attack, it continues for months. Breaches often go undetected for a long time.

**Log these:** logins (pass and fail), permission denials, password changes, admin actions and validation failures.

**Never log these:** passwords, tokens, card numbers or personal data you don't need.

```python
import json

def audit(event, user, **details):
    return json.dumps({"event": event, "user": user, **details})

print(audit("login_failed", "sam", ip="203.0.113.10", attempts=5))
```

Output:

```text
{"event": "login_failed", "user": "sam", "ip": "203.0.113.10", "attempts": 5}
```

A log nobody reads is useless, so **set alerts**, such as "100 failed logins in a minute".

## A10 Mishandling of Exceptional Conditions

This is new in 2025. Systems can become unsafe when something unexpected happens: an error skips a check, or an error message reveals secrets.

```python
def check_payment(service_is_down):
    if service_is_down:
        raise ConnectionError("Payment service unavailable")
    return True

def place_order_bad(service_is_down):
    try:
        check_payment(service_is_down)
    except Exception:
        pass                       # Error ignored, so the order goes through free!
    return "Order placed"

def place_order_good(service_is_down):
    try:
        check_payment(service_is_down)
    except ConnectionError:
        return "Please try again later"
    return "Order placed"

print(place_order_bad(True))
print(place_order_good(True))
```

Output:

```text
Order placed
Please try again later
```

**Prevent it:** fail closed, catch specific errors, roll back partial work with [[52 Transactions and ACID|transactions]], and test what happens when dependencies fail.

## Quick Reference

| Risk | One key defense |
|---|---|
| A01 Access control | Check ownership on every request |
| A02 Misconfiguration | Secure defaults, and no debug in production |
| A03 Supply chain | Lockfiles and dependency scanning |
| A04 Crypto | Argon2 or scrypt, and HTTPS |
| A05 Injection | Placeholders and output escaping |
| A06 Insecure design | Threat modelling |
| A07 Authentication | Rate limits and multi-factor login |
| A08 Integrity | Verify signatures |
| A09 Logging | Log security events and set alerts |
| A10 Exceptions | Fail closed |

The [OWASP Cheat Sheets](https://cheatsheetseries.owasp.org/) give practical detail for each.

## Common Mistakes

> [!warning] Watch out for these
> - Hiding a button, but leaving the API open
> - Trying to filter "bad words" instead of using placeholders
> - Writing your own login system
> - Using `random` for security tokens
> - Catching every exception and carrying on

## Practice

**1. Name the risk.**
- Changing `/orders/5` to `/orders/6` shows someone else's order
- An admin panel with the password `admin`
- Comments that can run scripts in other users' browsers
- 10,000 failed logins, and no alert

> [!example]- Answer to question 1
> A01, A02, A05, A09.

**2. Fix it.** Make this safe.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE books (title TEXT)")
db.execute("INSERT INTO books VALUES ('SQL Fun')")

def search(title):
    return db.execute("SELECT title FROM books WHERE title = '" + title + "'").fetchall()

print(search("SQL Fun"))
```

> [!example]- Answer to question 2
> ```python
> import sqlite3
>
> db = sqlite3.connect(":memory:")
> db.execute("CREATE TABLE books (title TEXT)")
> db.execute("INSERT INTO books VALUES ('SQL Fun')")
>
> def search(title):
>     return db.execute("SELECT title FROM books WHERE title = ?", (title,)).fetchall()
>
> print(search("SQL Fun"))
> print(search("' OR '1'='1"))
> ```
>
> Output:
>
> ```text
> [('SQL Fun',)]
> []
> ```

**3. Audit.** Which risks can you find here?

```python
import hashlib
import pickle

def save_user(password, profile_bytes):
    hashed = hashlib.md5(password.encode()).hexdigest()
    profile = pickle.loads(profile_bytes)
    return hashed, profile
```

> [!example]- Answer to question 3
> **A04:** MD5 with no salt is far too fast and weak for passwords. **A08:** `pickle.loads` on untrusted data can run an attacker's code. Use scrypt or Argon2, and JSON.

**5. Pagebound: borrow as someone else.** `POST /v1/loans` takes `{"book_id": 2, "member": "alex"}` from anyone. Which risk is it, and how would you fix it with what you built in Lab 2?

> [!example]- Answer to question 5
> **A01** again: the server trusts a name the caller typed. Fix it the same way as "My loans":
> - Pass the `Authorization` header to `v1_borrow`, and answer **401** when `sessions.user_for()` returns None.
> - Take the member from the token, `user["name"]`, never from the body. Only an admin may borrow *for* someone else.
> - Add a test where sam tries to borrow as alex.
>
> The rule to remember: **who someone is comes from the server's session, never from the request body.**

**6. Hands on.** Solve one [PortSwigger lab](https://portswigger.net/web-security) for each risk you can. Exploit it, explain it, and write the fix. That's the roadmap's mastery test.

## Can You Do This?

- [ ] Explain all ten risks in your own words
- [ ] Write an ownership check, and test it
- [ ] Prevent SQL injection and XSS
- [ ] Hash passwords with salt
- [ ] Verify a signed message
- [ ] Decide what to log, and what never to log
- [ ] Spot these risks in code review
- [ ] Find an IDOR and plain-text passwords in Pagebound, fix both, and prove it with a check and tests

## Summary

> [!success] Remember
> - **Check ownership on every request.**
> - **Keep data separate from commands.**
> - **Fail closed.** Errors must never open the door.
> - Your **dependencies** are part of your attack surface.

**Next:** [[47 Integration Testing]] →
