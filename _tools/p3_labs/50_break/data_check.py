"""Lab: what does the database let through? Plays a careless admin script.
Usage: python data_check.py   (stop the server first: this resets the demo data)
"""
import sqlite3

from store import Store

store = Store()
store.reset_demo()
store.borrow(2, "alex")  # Alex borrows Emma

BAD = [
    ("a loan for a book that doesn't exist", "INSERT INTO loans (book_id, member) VALUES (999, 'sam')"),
    ("a loan with no member", "INSERT INTO loans (book_id, member) VALUES (1, NULL)"),
    ("minus one copies on the shelf", "UPDATE books SET available = -1 WHERE id = 1"),
    ("7 of Emma's 5 copies on the shelf", "UPDATE books SET available = 7 WHERE id = 2"),
    ("delete Emma, which Alex still has", "DELETE FROM books WHERE id = 2"),
]
for label, sql in BAD:
    try:
        with store.connect() as db:  # the same connection the app uses
            db.execute(sql)
        print(f"ACCEPTED  {label}")
    except sqlite3.IntegrityError as error:
        print(f"refused   {label:<38} {error}")

print("\nAlex's 'My loans' screen shows:", store.member_loans("alex"))
