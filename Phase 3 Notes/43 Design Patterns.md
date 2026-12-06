---
title: Design Patterns
tags: [phase-3, design]
aliases: [Patterns, Factory, Strategy, Observer, Adapter, Decorator, Dependency Injection]
---

# Design Patterns

← [[42 SOLID Principles]] · [[Phase 3 - Start Here|Home]] · **Next:** [[44 API Design]] → · [[Software Engineering Roadmap#Design Patterns|Roadmap card]]

> [!abstract] After this note, you can
> Recognise common design patterns in real code, use them when they help, and remove them when they don't. You'll also use the **Strategy** pattern to let [[Pagebound - The Running Story|Pagebound]] lend new kinds of item without touching the old rules.

> [!bug] Incident Card · Pagebound
> **Wednesday, 10:00.** The library now lends **DVDs** (7 days) and keeps **magazines** in the reading room. A teammate added both with an `if/elif` in `loans.py`. This morning the library added **audiobooks** (21 days). The teammate added `"audiobook"` to the list of kinds that can be borrowed, and went for coffee.
>
> The first member to borrow an audiobook gets an error. So does the second.
>
> **Your job:** fix it so the next new kind can't break like this.

## Lab 1 - Break It

*About 10 minutes.* The store gets a `kind` for each item, and each loan gets a `due_on` date. The demo data now has a DVD (id 3), a magazine (id 4) and an audiobook (id 5).

> [!example]- store.py with kinds and due dates (complete file)
> %% embed _tools/p3_labs/43_break/store.py %%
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

Here is the teammate's `loans.py`. Look for the two places that know about kinds:

> %% embed _tools/p3_labs/43_break/loans.py %%
> ```python
> """The borrowing rules, now with different kinds of item."""
> import sys
> from datetime import date, timedelta
>
>
> def can_borrow(kind):
>     return kind in ("book", "dvd", "audiobook")  # magazines stay in the library
>
>
> def loan_days(kind):
>     if kind == "book":
>         return 14
>     elif kind == "dvd":
>         return 7
>     raise ValueError(f"unknown kind: {kind}")
>
>
> class LoanService:
>     def __init__(self, store, notifier):
>         self.store = store
>         self.notifier = notifier
>
>     def borrow(self, book_id, member):
>         kind = self.store.book_kind(book_id)
>         if kind is None:
>             return {"result": "no_such_book"}
>         if not can_borrow(kind):
>             return {"result": "not_for_loan"}
>         due_on = (date.today() + timedelta(days=loan_days(kind))).isoformat()
>         result = self.store.borrow(book_id, member, due_on)
>         if result["result"] == "ok":
>             try:
>                 self.notifier.loan_confirmed(member, book_id, result["loan_id"])
>             except OSError as error:  # The mail server is down. The loan still stands.
>                 print(f"Could not tell {member} about loan {result['loan_id']}: {error}",
>                       file=sys.stderr)
>         return result
> ```

The server's `STATUS` table also gets `"not_for_loan": 409`. Start the server, and borrow one of each:

```bash
python tryit.py POST borrow book_id=1 member=sam
python tryit.py POST borrow book_id=3 member=sam
python tryit.py POST borrow book_id=4 member=sam
python tryit.py POST borrow book_id=5 member=sam
```

```text
201 {"result": "ok", "loan_id": 1, "due_on": "2026-12-20"}
201 {"result": "ok", "loan_id": 2, "due_on": "2026-12-13"}
409 {"result": "not_for_loan"}
http.client.RemoteDisconnected: Remote end closed connection without response
```

Your dates will differ: they're 14 and 7 days from today. The server's terminal says `ValueError: unknown kind: audiobook`.

> [!bug] Shotgun surgery
> Knowledge about each kind is **spread out**: one list in `can_borrow()`, one chain in `loan_days()`, and soon a third in the fines code. Adding a kind means finding and editing every one. Miss one, and members get a crash. Programmers call this smell **shotgun surgery**: one change, many small wounds.
>
> (Your snapshot from [[41 Refactoring]] will also notice that borrow now returns `due_on`. That change is on purpose, so record a new snapshot.)

## The Big Idea

Builders don't invent an arch for each new bridge. They reuse a proven shape. A **design pattern** is a proven shape for a common software problem. It isn't code to copy. It's an idea you adapt.

Patterns also give teams a shared language. "Let's use an adapter here" says in three words what would otherwise take a paragraph.

![[pattern-families.svg]]

> [!warning] Solve the problem first
> Don't look for places to use patterns. Find a problem, then see if a pattern helps. Many famous patterns exist because of limits in older languages. In Python, a plain function often does the job.

## Creational Patterns - Making Objects

### Factory

**The problem:** creating an object involves a decision, and you don't want that decision scattered everywhere.

**Like:** ordering "a coffee" at a counter, without knowing how the machine works.

```python
class Email:
    def send(self, text):
        return f"Email: {text}"

class Sms:
    def send(self, text):
        return f"SMS: {text}"

def make_notifier(kind):
    notifiers = {"email": Email, "sms": Sms}
    if kind not in notifiers:
        raise ValueError(f"Unknown notifier: {kind}")
    return notifiers[kind]()

print(make_notifier("sms").send("hi"))
```

Output:

```text
SMS: hi
```

### Builder

**The problem:** an object has many optional parts, and one long constructor is hard to read.

**Like:** building a burger one layer at a time.

```python
class QueryBuilder:
    def __init__(self, table):
        self.table = table
        self.conditions = []
        self.max_rows = None

    def where(self, condition):
        self.conditions.append(condition)
        return self

    def limit(self, count):
        self.max_rows = count
        return self

    def build(self):
        sql = f"SELECT * FROM {self.table}"
        if self.conditions:
            sql = sql + " WHERE " + " AND ".join(self.conditions)
        if self.max_rows is not None:
            sql = sql + f" LIMIT {self.max_rows}"
        return sql

print(QueryBuilder("users").where("age > 18").where("active = 1").limit(10).build())
```

Output:

```text
SELECT * FROM users WHERE age > 18 AND active = 1 LIMIT 10
```

In Python, keyword arguments with defaults usually make this unnecessary. Use a builder when the construction has real steps.

### Singleton

**The idea:** only one instance of a class ever exists.

```python
class Config:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

print(Config() is Config())
```

Output:

```text
True
```

> [!danger] Singletons are often an anti-pattern
> It's a global variable in disguise. Hidden global state makes tests interfere with each other, and it hides what a class depends on. **Prefer creating one object at startup, and passing it in.** A Python module is already a natural single instance.

## Structural Patterns - Fitting Objects Together

### Adapter

**The problem:** you want to use something whose interface doesn't match yours.

![[adapter.svg]]

```python
class OldSmsLibrary:
    def transmit(self, number, body):
        return f"Sent '{body}' to {number}"

class SmsAdapter:
    def __init__(self, library, number):
        self.library = library
        self.number = number

    def send(self, text):
        return self.library.transmit(self.number, text)

notifier = SmsAdapter(OldSmsLibrary(), "0771234567")
print(notifier.send("hello"))
```

Output:

```text
Sent 'hello' to 0771234567
```

**This is very common** when wrapping third-party libraries. If you later switch providers, you change only the adapter.

### Decorator

**The problem:** you want to add behaviour without changing the original.

![[decorator.svg]]

**Like:** adding wrapping paper to a gift. It's still the same gift, with something extra around it.

Python has built-in syntax for wrapping functions, using `@`.

```python
import functools

def logged(function):
    @functools.wraps(function)
    def wrapper(*args):
        print(f"Calling {function.__name__}{args}")
        return function(*args)
    return wrapper

def retry(times):
    def decorate(function):
        @functools.wraps(function)
        def wrapper(*args):
            for attempt in range(times):
                try:
                    return function(*args)
                except ConnectionError:
                    print(f"Attempt {attempt + 1} failed")
            raise ConnectionError("All attempts failed")
        return wrapper
    return decorate

calls = 0

@logged
@retry(3)
def fetch(page):
    global calls
    calls = calls + 1
    if calls < 2:
        raise ConnectionError
    return f"page {page}"

print(fetch(7))
```

Output:

```text
Calling fetch(7,)
Attempt 1 failed
page 7
```

**Real uses:** logging, caching, retries, and checking logins. You've seen `@cache` in [[24 Dynamic Programming#Fix 1 - Memoization (Top-Down)]].

### Facade

**The problem:** a subsystem is complicated, but most callers need just one simple thing.

![[facade.svg]]

```python
class Decoder:
    def decode(self, file):
        return f"frames({file})"

class Encoder:
    def encode(self, frames):
        return f"mp4[{frames}]"

class VideoConverter:
    def convert(self, file):
        return Encoder().encode(Decoder().decode(file))

print(VideoConverter().convert("cat.mov"))
```

Output:

```text
mp4[frames(cat.mov)]
```

**Watch out:** a facade can grow into a "god class". Keep it thin.

### Proxy

**The problem:** you want to control access to an object: to check permissions, delay costly work, or cache results. A proxy has the same interface as the real thing.

**Like:** a bank card acting as a stand-in for the cash in your account.

```python
class RealImage:
    def __init__(self, path):
        print(f"Loading {path} from disk")
        self.path = path

    def show(self):
        return f"Showing {self.path}"

class LazyImage:
    def __init__(self, path):
        self.path = path
        self.real = None

    def show(self):
        if self.real is None:
            self.real = RealImage(self.path)
        return self.real.show()

image = LazyImage("cat.png")
print("Created, nothing loaded yet")
print(image.show())
print(image.show())
```

Output:

```text
Created, nothing loaded yet
Loading cat.png from disk
Showing cat.png
Showing cat.png
```

| Pattern | Same interface? | Purpose |
|---|---|---|
| **Adapter** | Changes it | Makes something fit |
| **Decorator** | Same | Adds behaviour |
| **Proxy** | Same | Controls access |
| **Facade** | New, simpler one | Hides complexity |

## Behavioural Patterns - How Objects Cooperate

### Strategy

**The problem:** you need to swap one algorithm for another.

![[strategy.svg]]

**Like:** choosing a route on a map: fastest, shortest or no tolls.

In Python, a strategy can simply be a function.

```python
def no_discount(price):
    return price

def member_discount(price):
    return price * 0.9

def sale_discount(price):
    return price * 0.5

def checkout(price, discount=no_discount):
    return discount(price)

print(checkout(100))
print(checkout(100, member_discount))
print(checkout(100, sale_discount))
```

Output:

```text
100
90.0
50.0
```

You've used this already: `sorted(items, key=len)` takes a strategy.

### Lab 2 - Fix It

*About 15 minutes.* Put everything about one kind **together**, in one small class: its **policy**. All policies have the same shape (`loan_days`, `can_borrow`), so the loan service can use any of them without knowing which one it has. That's the Strategy pattern. A dictionary maps each kind to its policy: a **registry**.

![[p3-strategy-registry.svg]]

> %% embed _tools/p3_labs/43/policies.py %%
> ```python
> """Loan rules per kind of item. Each kind is a small class: the Strategy pattern."""
>
>
> class LoanPolicy:
>     loan_days = 14       # the default rule
>     can_borrow = True
>
>
> class BookPolicy(LoanPolicy):
>     pass
>
>
> class DvdPolicy(LoanPolicy):
>     loan_days = 7
>
>
> class MagazinePolicy(LoanPolicy):
>     can_borrow = False   # read it in the library
>
>
> POLICIES = {"book": BookPolicy(), "dvd": DvdPolicy(), "magazine": MagazinePolicy()}
>
>
> def register(kind, policy):
>     """Add a new kind of item without editing anything above."""
>     POLICIES[kind] = policy
> ```

`loans.py` asks the policy, instead of keeping its own lists. An unknown kind is refused politely instead of crashing:

> [!example]- loans.py with policies (complete file)
> %% embed _tools/p3_labs/43/loans.py %%
> ```python
> """The borrowing rules. It asks the kind's policy, instead of an if/elif chain."""
> import sys
> from datetime import date, timedelta
>
> from policies import POLICIES
>
>
> class LoanService:
>     def __init__(self, store, notifier):
>         self.store = store
>         self.notifier = notifier
>
>     def borrow(self, book_id, member):
>         kind = self.store.book_kind(book_id)
>         if kind is None:
>             return {"result": "no_such_book"}
>         policy = POLICIES.get(kind)
>         if policy is None or not policy.can_borrow:  # unknown kinds are refused, safely
>             return {"result": "not_for_loan"}
>         due_on = (date.today() + timedelta(days=policy.loan_days)).isoformat()
>         result = self.store.borrow(book_id, member, due_on)
>         if result["result"] == "ok":
>             try:
>                 self.notifier.loan_confirmed(member, book_id, result["loan_id"])
>             except OSError as error:  # The mail server is down. The loan still stands.
>                 print(f"Could not tell {member} about loan {result['loan_id']}: {error}",
>                       file=sys.stderr)
>         return result
> ```

And audiobooks get their **own file**. Nothing above it changes. The server only imports it (`import audiobooks` at the top), which registers the kind.

> %% embed _tools/p3_labs/43/audiobooks.py %%
> ```python
> """A new kind of item, in its own file. Nothing else had to change."""
> from policies import LoanPolicy, register
>
>
> class AudiobookPolicy(LoanPolicy):
>     loan_days = 21
>
>
> register("audiobook", AudiobookPolicy())
> ```

Borrow one of each again:

```text
201 {"result": "ok", "loan_id": 1, "due_on": "2026-12-20"}
201 {"result": "ok", "loan_id": 2, "due_on": "2026-12-13"}
409 {"result": "not_for_loan"}
201 {"result": "ok", "loan_id": 3, "due_on": "2026-12-27"}
```

The audiobook is due in 21 days. The tests prove each rule, and the last one proves the big claim: a brand-new kind (tools, 3 days) works **without editing any old file**.

> [!example]- test_kinds.py
> %% embed _tools/p3_labs/43/test_kinds.py %%
> ```python
> """Each kind of item follows its own rule."""
> from datetime import date, timedelta
>
> import pytest
>
> import audiobooks  # registers the audiobook kind
> from loans import LoanService
> from policies import LoanPolicy, register
> from store import Store
>
>
> class FakeNotifier:
>     def loan_confirmed(self, member, book_id, loan_id):
>         pass
>
>
> @pytest.fixture
> def service(tmp_path):
>     store = Store(str(tmp_path / "test.db"))
>     store.reset_demo()
>     return LoanService(store, FakeNotifier())
>
>
> def due_in(days):
>     return (date.today() + timedelta(days=days)).isoformat()
>
>
> def test_books_are_due_in_14_days(service):
>     assert service.borrow(1, "sam")["due_on"] == due_in(14)
>
>
> def test_dvds_are_due_in_7_days(service):
>     assert service.borrow(3, "sam")["due_on"] == due_in(7)
>
>
> def test_magazines_stay_in_the_library(service):
>     assert service.borrow(4, "sam") == {"result": "not_for_loan"}
>
>
> def test_audiobooks_are_due_in_21_days(service):
>     assert service.borrow(5, "sam")["due_on"] == due_in(21)
>
>
> def test_a_new_kind_needs_no_old_code_changed(service):
>     class ToolPolicy(LoanPolicy):  # say the library starts lending tools
>         loan_days = 3
>     register("tool", ToolPolicy())
>     with service.store.connect() as db:
>         db.execute("INSERT INTO books (id, title, copies, available, kind) VALUES (6, 'Drill', 1, 1, 'tool')")
>     assert service.borrow(6, "sam")["due_on"] == due_in(3)
> ```

```text
.....................                                                    [100%]
21 passed in 0.54s
```

> [!success] Fixed, and proven
> Commit, and add to `LOG.md`:
>
> ```markdown
> ## 43 - The first audiobook loan crashed
> - **What broke:** "audiobook" was added to one list but not to the loan_days() chain.
> - **Why:** rules for each kind were spread over several if/elif chains (shotgun surgery).
> - **Fix:** one policy class per kind, in a registry (Strategy). New kinds go in their own file.
>   5 new tests (21 total), including a new kind with no old code changed.
> ```

> [!tip] Don't reach for a pattern too early
> With only books, the `if` was fine. The pattern started paying when the **third** kind arrived and the chains began to repeat. That's the usual sign: the same `if/elif` on the same value, in more than one place.

### Observer

**The problem:** many parts of your system need to react to something, but the source shouldn't know about them.

![[observer.svg]]

**Like:** subscribing to a channel. The creator posts once, and all subscribers get it.

```python
class EventBus:
    def __init__(self):
        self.listeners = {}

    def subscribe(self, event, listener):
        self.listeners.setdefault(event, []).append(listener)

    def publish(self, event, data):
        for listener in self.listeners.get(event, []):
            listener(data)

bus = EventBus()
bus.subscribe("order_placed", lambda order: print(f"Email for {order}"))
bus.subscribe("order_placed", lambda order: print(f"Stock update for {order}"))

bus.publish("order_placed", "order 42")
```

Output:

```text
Email for order 42
Stock update for order 42
```

**Watch out:** the flow becomes harder to follow, because no line says what happens next. And forgotten listeners can [[38 Memory Management#You Can Still Leak in Python|leak memory]].

### Command

**The problem:** you want to treat an action as an object, so you can queue, log or undo it.

**Like:** a waiter writing your order on a ticket. The ticket can wait in a queue, and it can be cancelled.

```python
class AddText:
    def __init__(self, document, text):
        self.document = document
        self.text = text

    def run(self):
        self.document.append(self.text)

    def undo(self):
        self.document.pop()

document = []
history = []

for word in ["Hello", "wrold"]:
    command = AddText(document, word)
    command.run()
    history.append(command)

print(document)
history.pop().undo()
print(document)
```

Output:

```text
['Hello', 'wrold']
['Hello']
```

### State

**The problem:** behaviour depends on the current state, and `if` chains are spreading. You met states in [[01 Computational Thinking#State - What Is True Right Now]].

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Paid: pay
    Paid --> Shipped: ship
    Pending --> Cancelled: cancel
    Paid --> Cancelled: cancel
    Shipped --> [*]
    Cancelled --> [*]
```

A simple transition table is often all that you need:

```python
ALLOWED = {
    ("pending", "pay"): "paid",
    ("paid", "ship"): "shipped",
    ("pending", "cancel"): "cancelled",
    ("paid", "cancel"): "cancelled",
}

class Order:
    def __init__(self):
        self.state = "pending"

    def apply(self, action):
        key = (self.state, action)
        if key not in ALLOWED:
            raise ValueError(f"Can't {action} an order that is {self.state}")
        self.state = ALLOWED[key]

order = Order()
order.apply("pay")
order.apply("ship")
print(order.state)

try:
    order.apply("cancel")
except ValueError as error:
    print(error)
```

Output:

```text
shipped
Can't cancel an order that is shipped
```

Now invalid moves simply can't happen, and all the rules are in one place.

### Iterator

**The problem:** you want to go through a collection, without knowing how it's stored. Python builds this in: it's what makes `for` work. A **generator** is the easiest way to write one.

```python
def countdown(start):
    while start > 0:
        yield start
        start = start - 1

for number in countdown(3):
    print(number)
```

Output:

```text
3
2
1
```

`yield` pauses the function, and hands back one value. So you can process a huge file one line at a time, using very little memory.

## Dependency Injection

![[dependency-injection.svg]]

**Pass in what a class needs, rather than creating it inside.** It's the most useful idea on this page, and it's how you apply [[42 SOLID Principles#D - Dependency Inversion|dependency inversion]].

```python
class Clock:
    def hour(self):
        import datetime
        return datetime.datetime.now().hour

class FakeClock:
    def __init__(self, hour):
        self.fixed_hour = hour

    def hour(self):
        return self.fixed_hour

class Greeter:
    def __init__(self, clock):
        self.clock = clock

    def greet(self):
        return "Good morning" if self.clock.hour() < 12 else "Good afternoon"

print(Greeter(FakeClock(9)).greet())
print(Greeter(FakeClock(15)).greet())
```

Output:

```text
Good morning
Good afternoon
```

No special framework is needed. Many frameworks automate it, such as Spring in Java.

## Concurrency Patterns

Two patterns from [[37 Concurrency and Parallelism]]:

- **Producer-consumer:** some threads add work to a queue, and others take it. See [[37 Concurrency and Parallelism#Worked Example - A Thread-Safe Bounded Queue]].
- **Thread pool:** a fixed team of workers. See [[37 Concurrency and Parallelism#Thread Pools and Futures]].

## Anti-Patterns

An **anti-pattern** is a common "solution" that causes more trouble than it solves.

| Anti-pattern | What it is | Better |
|---|---|---|
| **God object** | One class knows and does everything | Split it |
| **Spaghetti code** | No structure, with jumps everywhere | Small functions, clear layers |
| **Golden hammer** | Using your favourite tool for everything | Fit the tool to the problem |
| **Premature optimization** | Tuning before measuring | Measure first |
| **Copy-paste programming** | Duplicating code instead of understanding it | Extract and reuse |
| **Patternitis** | Using patterns for their own sake | Use the simplest thing that works |

## Which Pattern Do I Need?

```mermaid
flowchart TD
    A{What's the problem?} -->|Choosing which class to create| B[Factory]
    A -->|Interface doesn't fit| C[Adapter]
    A -->|Add behaviour around something| D[Decorator]
    A -->|Complicated subsystem| E[Facade]
    A -->|Swap an algorithm| F[Strategy]
    A -->|Others react to an event| G[Observer]
    A -->|Actions you can undo or queue| H[Command]
    A -->|Behaviour depends on status| I[State]
    A -->|Hard to test| J[Dependency injection]
```

## Common Mistakes

> [!warning] Watch out for these
> - Learning a pattern, then forcing it into your next project
> - Using a class where a function would do
> - Using singletons as hidden global variables
> - Naming things after patterns, as in `UserFactoryStrategyManager`
> - Adding layers "for flexibility" that nobody ever uses

## Practice

**1. Name the pattern.**
- `sorted(words, key=str.lower)`
- `@login_required` above a web route
- A class that wraps a payment library, so it matches your interface
- Undo in a text editor
- `for line in file:`

> [!example]- Answer to question 1
> Strategy, Decorator, Adapter, Command, Iterator.

**2. Use a strategy.** Replace this `if` chain with functions.

```python
def area(shape, size):
    if shape == "square":
        return size ** 2
    if shape == "circle":
        return round(3.14 * size ** 2, 2)

print(area("square", 3))
```

> [!example]- Answer to question 2
> ```python
> def square(size):
>     return size ** 2
>
> def circle(size):
>     return round(3.14 * size ** 2, 2)
>
> AREAS = {"square": square, "circle": circle}
>
> print(AREAS["square"](3))
> print(AREAS["circle"](1))
> ```
>
> Output:
>
> ```text
> 9
> 3.14
> ```

**3. Write a decorator.** Write `@timer`, which prints how long a function takes.

> [!example]- Answer to question 3
> ```python
> import functools
> import time
>
> def timer(function):
>     @functools.wraps(function)
>     def wrapper(*args):
>         start = time.perf_counter()
>         result = function(*args)
>         print(f"{function.__name__} took under a second: {time.perf_counter() - start < 1}")
>         return result
>     return wrapper
>
> @timer
> def add(a, b):
>     return a + b
>
> print(add(2, 3))
> ```
>
> Output:
>
> ```text
> add took under a second: True
> 5
> ```

**4. Remove a pattern.** Why is this over-engineered? Simplify it.

```python
class GreeterFactory:
    def create(self):
        return Greeter()

class Greeter:
    def greet(self, name):
        return f"Hello, {name}"

print(GreeterFactory().create().greet("Sam"))
```

> [!example]- Answer to question 4
> The factory makes no decision, and the class holds no state. A function is enough:
> ```python
> def greet(name):
>     return f"Hello, {name}"
>
> print(greet("Sam"))
> ```
>
> Output:
>
> ```text
> Hello, Sam
> ```

**5. Roadmap exercise.** Find five patterns in an open-source framework that you use, such as Django or Flask, and write down why each was used. See [Refactoring.Guru](https://refactoring.guru/design-patterns) for more.

## Can You Do This?

- [ ] Replace repeated if/elif chains with a Strategy registry
- [ ] Name the three families, with examples
- [ ] Explain why singletons are risky
- [ ] Tell adapter, decorator, proxy and facade apart
- [ ] Write your own decorator
- [ ] Use a strategy to replace an `if` chain
- [ ] Use dependency injection to make code testable
- [ ] Recognise patterns in framework code
- [ ] Remove a pattern that adds no value

## Summary

> [!success] Remember
> - A pattern is a **proven idea**, not code to copy.
> - **Find the problem first.**
> - In Python, a **function** is often enough.
> - **Dependency injection** gives you the most value for the least cost.
> - Remove patterns that don't pay for themselves.

**Next:** [[44 API Design]] →
