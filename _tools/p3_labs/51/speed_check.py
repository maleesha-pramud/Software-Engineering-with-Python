"""Lab: Pagebound after a year. 100,000 books and lots of loans. How fast are the busy queries?
Usage: python speed_check.py [loans]   (stop the server first: this resets the demo data)
"""
import random
import sys
import time

from store import Store

LOANS = int(sys.argv[1]) if len(sys.argv) > 1 else 300_000
store = Store()
store.reset_demo()
store.borrow(2, "alex")  # Alex's one loan: Emma
random.seed(1)
start = time.perf_counter()
with store.connect() as db:
    db.executemany("INSERT INTO books (title, copies, available) VALUES (?, 3, 3)",
                   [(f"Book {n:06}",) for n in range(100_000)])
    db.executemany("INSERT INTO loans (book_id, member, returned) VALUES (?, ?, ?)",
                   [(random.randint(1, 100_005), f"member{random.randint(1, 20_000)}",
                     int(random.random() < 0.95)) for _ in range(LOANS)])


def timed(label, run, sql):
    start = time.perf_counter()
    for _ in range(20):
        run()
    ms = (time.perf_counter() - start) / 20 * 1000
    with store.connect() as db:
        plan = " / ".join(row[3] for row in db.execute("EXPLAIN QUERY PLAN " + sql, ("x",) * sql.count("?")))
    print(f"{label:<22} {ms:8.2f} ms   plan: {plan}")


print(f"100,005 books and {LOANS + 1:,} loans, loaded in {time.perf_counter() - start:.1f} s.\n")
timed("'My loans' for alex", lambda: store.member_loans("alex"),
      "SELECT loans.id FROM loans JOIN books ON books.id = loans.book_id"
      " WHERE loans.member = ? AND loans.returned = 0")
timed("one book's page", lambda: store.get_book(2),
      "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned = 0")
