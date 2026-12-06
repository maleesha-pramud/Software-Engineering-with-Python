---
title: SOLID Principles
tags: [phase-3, design]
aliases: [SOLID, Single Responsibility, Dependency Inversion]
---

# SOLID Principles

← [[41 Refactoring]] · [[Phase 3 - Start Here|Home]] · **Next:** [[43 Design Patterns]] → · [[Software Engineering Roadmap#SOLID Principles|Roadmap card]]

> [!abstract] After this note, you can
> Use five design principles to keep code easy to change, and, just as importantly, tell when **not** to use them. You'll also untangle email from borrowing in [[Pagebound - The Running Story|Pagebound]], so a broken mail server can't stop members borrowing.

> [!bug] Incident Card · Pagebound
> **Tuesday, 09:00.** Members asked for a confirmation email when they borrow. A teammate added it in ten minutes, right inside `Store.borrow()`.
>
> This morning the mail server is down for maintenance. Nobody can borrow anything. Every Borrow button spins for seconds, then fails. And on your laptop, which has no mail server, three tests that passed yesterday now fail.
>
> **Your job:** make email a separate job, so a mail problem stays a mail problem.

## Lab 1 - Break It

*About 10 minutes.* Here is the teammate's change to `store.py`: a new `send_confirmation()` function, called at the end of `borrow()`.

> [!example]- store.py with email inside borrow (complete file)
> %% embed _tools/p3_labs/42_break/store.py %%
> ```python
> import smtplib
> import sqlite3
> import threading
> import time
> from contextlib import contextmanager
> from email.message import EmailMessage
>
>
> def send_confirmation(member, book_id):
>     message = EmailMessage()
>     message["From"] = "loans@pagebound.example"
>     message["To"] = f"{member}@pagebound.example"
>     message["Subject"] = f"You borrowed book {book_id}"
>     message.set_content("Enjoy your book! Please return it within 14 days.")
>     with smtplib.SMTP("localhost", 2525, timeout=5) as mail_server:
>         mail_server.send_message(message)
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
>                 send_confirmation(member, book_id)  # New: email the member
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

Nothing listens on port 2525 on your laptop, just like the mail server this morning. Start the server and borrow:

```bash
python tryit.py POST borrow book_id=1 member=sam
python tryit.py GET books/1
```

```text
http.client.RemoteDisconnected: Remote end closed connection without response
200 {"id": 1, "title": "Dune", "copies": 3, "available": 3, "loans": 0}
```

The borrow **hung for about 4.5 seconds**, then crashed. In the server's terminal: `ConnectionRefusedError: [WinError 10061] ... actively refused it` (on Linux: `[Errno 111] Connection refused`). And the loan is gone: the error happened inside the database transaction, so the whole borrow was **undone**. Now run the tests:

```bash
python -m pytest -q
```

```text
FAILED test_return.py::test_return_puts_the_copy_back - ConnectionRefusedErro...
FAILED test_return.py::test_cannot_return_the_same_loan_twice - ConnectionRef...
FAILED test_return.py::test_open_loans_count_drops_after_return - ConnectionR...
3 failed, 10 passed in 12.81s
```

> [!bug] One class, two jobs
> `Store` now does two jobs: **saving loans** and **sending email**. So a change in one (the mail server) breaks the other (borrowing). The tests can't borrow without sending a real email, so they fail on any laptop, and they're slow: 12.8 seconds instead of under one.
>
> Two of the SOLID principles are about exactly this: **S** (one reason to change) and **D** (pass in what you depend on).

## The Big Idea

Requirements always change. Good design means that a change touches a little code, not everything. **SOLID** is a set of five guidelines for achieving that, collected by Robert C. Martin.

![[solid-overview.svg]]

> [!warning] They are tools, not rules
> Applied everywhere, they create piles of tiny classes that nobody can follow. Use them to fix real pain, or to prepare for a change you can actually see coming. **Simple code you can change later is usually better than clever code built for a future that never comes.**

## S - Single Responsibility

> A class should have **one reason to change**.

Think of a Swiss Army knife. It's handy on a hike, but in a kitchen you want separate tools. If the blade breaks, you don't want to lose the scissors too.

![[srp.svg]]

**The test:** who would ask for this code to change? If the accountants want a new tax rule and the marketing team wants a new email design, those shouldn't be in the same class.

**Before:**

```python
class Invoice:
    def __init__(self, items):
        self.items = items

    def total(self):
        return sum(price for name, price in self.items)

    def to_text(self):                  # Formatting: a different reason to change
        return f"Total: {self.total()}"

    def save(self, path):               # Storage: another reason to change
        with open(path, "w") as file:
            file.write(self.to_text())

print(Invoice([("Tea", 50)]).to_text())
```

**After:**

```python
class Invoice:
    def __init__(self, items):
        self.items = items

    def total(self):
        return sum(price for name, price in self.items)

class InvoiceFormatter:
    def to_text(self, invoice):
        return f"Total: {invoice.total()}"

class InvoiceFile:
    def save(self, text, path):
        with open(path, "w") as file:
            file.write(text)

invoice = Invoice([("Tea", 50), ("Cake", 120)])
text = InvoiceFormatter().to_text(invoice)
InvoiceFile().save(text, "invoice.txt")
print(text)
```

Output:

```text
Total: 170
```

Now the money logic can be tested with no files or formatting. The same goes for functions, too: `calculate_and_save_and_email()` is a warning sign.

**Don't overdo it.** A small script doesn't need three classes. Split when the parts actually change separately.

## O - Open/Closed

> Code should be **open for extension, but closed for modification**.

Think of a power strip. You can plug in a new lamp without rewiring the house.

![[ocp.svg]]

**Before:** each new payment type means editing this function, and risking the ones that already work.

```python
def pay(kind, amount):
    if kind == "card":
        return f"Charged {amount} to card"
    elif kind == "cash":
        return f"Received {amount} in cash"
    raise ValueError(kind)

print(pay("card", 10))
```

**After:** a new payment type is simply a new class. No existing code changes.

```python
class CardPayment:
    def pay(self, amount):
        return f"Charged {amount} to card"

class CashPayment:
    def pay(self, amount):
        return f"Received {amount} in cash"

class CryptoPayment:                # Added later. Nothing else changed.
    def pay(self, amount):
        return f"Sent {amount} in crypto"

def checkout(payment, amount):
    print(payment.pay(amount))

checkout(CardPayment(), 10)
checkout(CryptoPayment(), 10)
```

Output:

```text
Charged 10 to card
Sent 10 in crypto
```

**When not to use it:** you can't predict everything. Wait until the second or third variation appears, then refactor. Two `if` branches are fine.

## L - Liskov Substitution

> A child class must work **anywhere its parent is expected**.

If it looks like a duck and quacks like a duck, but it needs batteries, you have the wrong abstraction. Named after computer scientist Barbara Liskov.

![[lsp.svg]]

**The classic trap:** mathematically, a square is a rectangle. But in code, it breaks a promise.

```python
class Rectangle:
    def __init__(self, width, height):
        self.width = width
        self.height = height

    def set_width(self, width):
        self.width = width

    def area(self):
        return self.width * self.height

class Square(Rectangle):
    def __init__(self, side):
        super().__init__(side, side)

    def set_width(self, width):       # Must keep the sides equal
        self.width = width
        self.height = width

def stretch(shape):
    shape.set_width(10)
    return shape.area()

print(stretch(Rectangle(2, 3)))
print(stretch(Square(3)))
```

Output:

```text
30
100
```

Code using a `Rectangle` expects that `set_width` leaves the height alone. `Square` breaks that promise, so the caller gets a surprise.

**A fix:** don't use inheritance here. Let them share a small interface.

```python
class Rectangle:
    def __init__(self, width, height):
        self.width = width
        self.height = height

    def area(self):
        return self.width * self.height

class Square:
    def __init__(self, side):
        self.side = side

    def area(self):
        return self.side ** 2

for shape in [Rectangle(2, 3), Square(3)]:
    print(shape.area())
```

Output:

```text
6
9
```

**Warning signs of a violation:**

- A child method raises `NotImplementedError`
- Callers check `isinstance(x, Child)` before calling a method
- A child method does nothing, or does something surprising

## I - Interface Segregation

> Don't force anyone to depend on **methods they don't use**.

A restaurant has separate menus for food, drinks and desserts. You don't need to read the whole book just for a coffee.

![[isp.svg]]

```python
from abc import ABC, abstractmethod

class Printer(ABC):
    @abstractmethod
    def print_page(self, text): ...

class Scanner(ABC):
    @abstractmethod
    def scan(self): ...

class BasicPrinter(Printer):
    def print_page(self, text):
        return f"Printed {text}"

class OfficeMachine(Printer, Scanner):
    def print_page(self, text):
        return f"Printed {text}"

    def scan(self):
        return "Scanned"

print(BasicPrinter().print_page("hi"))
print(OfficeMachine().scan())
```

Output:

```text
Printed hi
Scanned
```

`BasicPrinter` no longer needs a fake `scan()`. And code that only prints can ask for a `Printer`, so it can't call anything else.

> [!tip] Python's lighter version
> Python often doesn't need formal interfaces. Any object with the right method works. This is called **duck typing**. `typing.Protocol` lets you name that expectation without inheritance.

## D - Dependency Inversion

> High-level code shouldn't depend on low-level details. **Both should depend on an abstraction.**

A lamp doesn't care which power station made its electricity. It only knows the wall socket. The socket is the abstraction.

![[dip.svg]]

**Before:** the business logic is tied to one database. You can't test it without that database.

```python
class MySqlDatabase:
    def save(self, order):
        return f"Saved {order} to MySQL"

class OrderService:
    def __init__(self):
        self.db = MySqlDatabase()      # Hard-wired

    def place(self, order):
        return self.db.save(order)

print(OrderService().place("order 1"))
```

**After:** `OrderService` only knows that it needs **something with a `save` method**.

```python
from typing import Protocol

class OrderStore(Protocol):
    def save(self, order): ...

class SqlStore:
    def save(self, order):
        return f"Saved {order} to SQL"

class MemoryStore:
    def __init__(self):
        self.orders = []

    def save(self, order):
        self.orders.append(order)
        return f"Remembered {order}"

class OrderService:
    def __init__(self, store: OrderStore):
        self.store = store

    def place(self, order):
        return self.store.save(order)

print(OrderService(SqlStore()).place("order 1"))

memory = MemoryStore()
print(OrderService(memory).place("order 2"))
print(memory.orders)
```

Output:

```text
Saved order 1 to SQL
Remembered order 2
['order 2']
```

Passing the dependency in like this is called **dependency injection**. See [[43 Design Patterns#Dependency Injection]]. It's what makes code easy to test, because tests can pass a fast fake.

### Lab 2 - Fix It

*About 20 minutes.* Undo the change to `store.py` (`git restore store.py`): it goes back to only storing. Then split the jobs.

![[p3-notifier-split.svg]]

**S: one job each.** A notifier knows how to tell a member. There are two, with the same method, so either can be used:

> %% embed _tools/p3_labs/42/notifiers.py %%
> ```python
> """Ways to tell a member about a loan. Each one has the same method: loan_confirmed()."""
> import smtplib
> from email.message import EmailMessage
>
>
> class EmailNotifier:
>     """Sends a real email through a mail server."""
>
>     def __init__(self, host, port=25):
>         self.host, self.port = host, port
>
>     def loan_confirmed(self, member, book_id, loan_id):
>         message = EmailMessage()
>         message["From"] = "loans@pagebound.example"
>         message["To"] = f"{member}@pagebound.example"
>         message["Subject"] = f"You borrowed book {book_id}"
>         message.set_content("Enjoy your book! Please return it within 14 days.")
>         with smtplib.SMTP(self.host, self.port, timeout=5) as mail_server:
>             mail_server.send_message(message)
>
>
> class LogNotifier:
>     """For development: writes a line to a file instead of sending an email."""
>
>     def __init__(self, path="sent_emails.log"):
>         self.path = path
>
>     def loan_confirmed(self, member, book_id, loan_id):
>         with open(self.path, "a") as log:
>             log.write(f"loan {loan_id}: confirmation sent to {member}\n")
> ```

**D: pass the notifier in.** A new `LoanService` holds the borrowing rules. It doesn't create a notifier, and doesn't care which kind it gets. If telling the member fails, the loan **still stands**:

> %% embed _tools/p3_labs/42/loans.py %%
> ```python
> """The borrowing rules, in one place. It doesn't know HOW members are told: it's given a notifier."""
> import sys
>
>
> class LoanService:
>     def __init__(self, store, notifier):
>         self.store = store          # knows how to save loans
>         self.notifier = notifier    # knows how to tell the member
>
>     def borrow(self, book_id, member):
>         result = self.store.borrow(book_id, member)
>         if result["result"] == "ok":
>             try:
>                 self.notifier.loan_confirmed(member, book_id, result["loan_id"])
>             except OSError as error:  # The mail server is down. The loan still stands.
>                 print(f"Could not tell {member} about loan {result['loan_id']}: {error}",
>                       file=sys.stderr)
>         return result
> ```

The server chooses the notifier from the environment, like the port in [[36 Operating Systems]], and the borrow route calls the service instead of the store:

> [!example]- server.py with the loan service (complete file)
> %% embed _tools/p3_labs/42/server.py %%
> ```python
> import json
> import os
> import sys
> from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
> from urllib.parse import parse_qs, urlparse
>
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

Now the tests can pass in **fakes**: notifiers that only remember what they were asked to send, or that always fail. No mail server, no waiting.

> %% embed _tools/p3_labs/42/test_loans.py %%
> ```python
> """LoanService with fake notifiers: no mail server needed, and each test takes milliseconds."""
> import pytest
>
> from loans import LoanService
> from store import Store
>
>
> class FakeNotifier:
>     def __init__(self):
>         self.sent = []
>
>     def loan_confirmed(self, member, book_id, loan_id):
>         self.sent.append((member, book_id, loan_id))
>
>
> class BrokenNotifier:
>     def loan_confirmed(self, member, book_id, loan_id):
>         raise ConnectionRefusedError("the mail server is down")
>
>
> @pytest.fixture
> def store(tmp_path):
>     s = Store(str(tmp_path / "test.db"))
>     s.reset_demo()
>     return s
>
>
> def test_a_loan_sends_one_confirmation(store):
>     notifier = FakeNotifier()
>     result = LoanService(store, notifier).borrow(1, "sam")
>     assert notifier.sent == [("sam", 1, result["loan_id"])]
>
>
> def test_no_copy_left_sends_nothing(store):
>     notifier = FakeNotifier()
>     service = LoanService(store, notifier)
>     for member in ["a", "b", "c"]:
>         service.borrow(1, member)
>     assert service.borrow(1, "d") == {"result": "none_left"}
>     assert len(notifier.sent) == 3
>
>
> def test_a_broken_mail_server_does_not_undo_the_loan(store):
>     result = LoanService(store, BrokenNotifier()).borrow(1, "sam")
>     assert result["result"] == "ok"
>     assert store.get_book(1)["available"] == 2
> ```

```bash
python -m pytest -q
```

```text
................                                                         [100%]
16 passed in 0.33s
```

Start the server and borrow again:

```text
201 {"result": "ok", "loan_id": 1}
```

0.27 seconds, and `sent_emails.log` says `loan 1: confirmation sent to sam`. Now pretend production's mail server is down: `MAIL_HOST=localhost python server.py` in Git Bash (or `$env:MAIL_HOST="localhost"` first in PowerShell). Borrow again:

```text
201 {"result": "ok", "loan_id": 1}
200 {"id": 1, "title": "Dune", "copies": 3, "available": 2, "loans": 1}
```

The server says `Could not tell sam about loan 1: [WinError 10061] ...`, and the loan stands.

> [!success] Fixed, and proven
> Commit, and add to `LOG.md`:
>
> ```markdown
> ## 42 - The mail server went down, and nobody could borrow
> - **What broke:** email was sent inside Store.borrow(); a mail error undid the loan; tests needed a mail server.
> - **Why:** one class with two jobs, and a hard-wired dependency.
> - **Fix:** notifiers (Email, Log) passed into a LoanService; a failed email doesn't undo the loan.
>   16 tests in 0.33 s, with fakes.
> ```

> [!info] One problem left
> With a real but slow mail server, the member still waits while the email goes out. In Phase 4, [[58 Message Queues]] moves the email to a background worker, and borrowing takes milliseconds. Your notifier design makes that change easy.

## All Five Together

| Principle | Question to ask | Warning sign |
|---|---|---|
| **S**ingle responsibility | Who would ask for this to change? | The word "and" in a class's description |
| **O**pen/closed | Can I add a case without editing old code? | The same `if` chain growing in many places |
| **L**iskov | Does a child keep its parent's promises? | `isinstance` checks |
| **I**nterface segregation | Does anyone implement fake methods? | `raise NotImplementedError` |
| **D**ependency inversion | Can I test this without a database? | `self.db = RealDb()` inside a constructor |

## When Not to Use Them

| Situation | Better choice |
|---|---|
| A small script or prototype | Keep it simple |
| Only one implementation, and no second in sight | Skip the interface |
| A change you're only guessing about | Wait for real need |
| It takes five files to follow a simple action | You've gone too far |

> [!example] Over-engineering
> `UserFactoryProviderImpl` builds a `UserFactory`, which makes a `User`, which has one field. Each piece is "SOLID", yet the code is much harder to read than `User(name)`.

**The mastery test on the roadmap:** can you argue when **not** to apply one? The best engineers see both the benefit and the cost.

## Common Mistakes

> [!warning] Watch out for these
> - Applying every principle to every class
> - Adding interfaces with only one implementation "just in case"
> - Thinking that SRP means "one method per class"
> - Using inheritance to reuse code, which often breaks Liskov
> - Treating these as laws in code review

## Practice

**1. Which principle?** Which one does each break?
- A `Report` class that builds, saves and emails reports
- `class Penguin(Bird)`, where `fly()` raises an error
- `self.client = StripeClient()` inside `CheckoutService`
- Adding a new shipping type means editing six `if` chains

> [!example]- Answer to question 1
> Single Responsibility, Liskov, Dependency Inversion, Open/Closed.

**2. Refactor.** Make this testable without sending real emails.

```python
class EmailSender:
    def send(self, to, text):
        print(f"Sending a real email to {to}")

class SignupService:
    def signup(self, email):
        EmailSender().send(email, "Welcome!")
        return True

print(SignupService().signup("a@example.com"))
```

> [!example]- Answer to question 2
> ```python
> class FakeEmailSender:
>     def __init__(self):
>         self.sent = []
>
>     def send(self, to, text):
>         self.sent.append(to)
>
> class SignupService:
>     def __init__(self, sender):
>         self.sender = sender
>
>     def signup(self, email):
>         self.sender.send(email, "Welcome!")
>         return True
>
> fake = FakeEmailSender()
> SignupService(fake).signup("a@example.com")
> print(fake.sent)
> ```
>
> Output:
>
> ```text
> ['a@example.com']
> ```

**3. Judgment call.** You have one notification type, email, and no plans for others. Should you add a `Notifier` interface?

> [!example]- Answer to question 3
> Probably not yet, unless you need it for testing. A plain class is simpler, and you can add the interface in minutes when a second type really appears.

**4. Roadmap exercise.** Find a "god class" in your own code, perhaps from [[34 Phase 2 Final Project]]. Split it using these principles. Write down what improved, and whether anything got worse.

## Can You Do This?

- [ ] Split a class that does two jobs, and pass the dependency in
- [ ] Test code that sends email with a fake, in milliseconds
- [ ] Explain each letter with your own example
- [ ] Split a class that has many reasons to change
- [ ] Replace a growing `if` chain with new classes
- [ ] Spot a Liskov violation
- [ ] Inject a dependency, and test with a fake
- [ ] Argue when **not** to apply a principle

## Summary

> [!success] Remember
> - **S:** one reason to change.
> - **O:** add new code rather than editing old code.
> - **L:** children keep their parents' promises.
> - **I:** small, focused interfaces.
> - **D:** depend on abstractions, and pass them in.
> - **Use them to reduce pain, not to follow rules.**

**Next:** [[43 Design Patterns]] →
