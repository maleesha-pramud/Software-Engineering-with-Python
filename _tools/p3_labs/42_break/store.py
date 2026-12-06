import smtplib
import sqlite3
import threading
import time
from contextlib import contextmanager
from email.message import EmailMessage


def send_confirmation(member, book_id):
    message = EmailMessage()
    message["From"] = "loans@pagebound.example"
    message["To"] = f"{member}@pagebound.example"
    message["Subject"] = f"You borrowed book {book_id}"
    message.set_content("Enjoy your book! Please return it within 14 days.")
    with smtplib.SMTP("localhost", 2525, timeout=5) as mail_server:
        mail_server.send_message(message)


class Store:
    def __init__(self, path="pagebound.db"):
        self.path = path
        self.borrow_lock = threading.Lock()

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        try:
            with db:  # Save on success, undo on error
                yield db
        finally:
            db.close()

    def reset_demo(self):
        """Wipe everything and add fresh demo data."""
        with self.connect() as db:
            db.executescript("""
                DROP TABLE IF EXISTS books;
                DROP TABLE IF EXISTS loans;
                DROP TABLE IF EXISTS users;
                CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT, copies INTEGER, available INTEGER);
                CREATE TABLE loans (id INTEGER PRIMARY KEY, book_id INTEGER, member TEXT, returned INTEGER DEFAULT 0);
                CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, password TEXT, is_admin INTEGER);
                INSERT INTO books VALUES (1, 'Dune', 3, 3), (2, 'Emma', 5, 5);
                INSERT INTO users VALUES (1, 'admin', 'Tr0ub4dor&3', 1), (2, 'sam', 'pass123', 0);
            """)

    def get_book(self, book_id):
        with self.connect() as db:
            row = db.execute(
                "SELECT id, title, copies, available FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if row is None:
                return None
            loans = db.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND returned = 0", (book_id,)
            ).fetchone()[0]
        return {"id": row[0], "title": row[1], "copies": row[2], "available": row[3], "loans": loans}

    def borrow(self, book_id, member):
        with self.borrow_lock:  # One borrower at a time
            with self.connect() as db:
                row = db.execute("SELECT available FROM books WHERE id = ?", (book_id,)).fetchone()
                if row is None:
                    return {"result": "no_such_book"}
                if row[0] < 1:
                    return {"result": "none_left"}
                time.sleep(0.01)  # Pretend: check the member's fines, and so on
                db.execute("UPDATE books SET available = ? WHERE id = ?", (row[0] - 1, book_id))
                cursor = db.execute("INSERT INTO loans (book_id, member) VALUES (?, ?)", (book_id, member))
                send_confirmation(member, book_id)  # New: email the member
                return {"result": "ok", "loan_id": cursor.lastrowid}

    def return_book(self, loan_id):
        with self.connect() as db:
            row = db.execute(
                "SELECT book_id FROM loans WHERE id = ? AND returned = 0", (loan_id,)
            ).fetchone()
            if row is None:
                return {"result": "no_such_loan"}  # unknown, or already returned
            db.execute("UPDATE loans SET returned = 1 WHERE id = ?", (loan_id,))
            db.execute("UPDATE books SET available = available + 1 WHERE id = ?", (row[0],))
        return {"result": "returned"}

    def search(self, text):
        with self.connect() as db:
            sql = f"SELECT id, title, available FROM books WHERE title LIKE '%{text}%'"
            return [list(row) for row in db.execute(sql).fetchall()]

    def login(self, name, password):
        with self.connect() as db:
            sql = f"SELECT id, name, is_admin FROM users WHERE name = '{name}' AND password = '{password}'"
            row = db.execute(sql).fetchone()
        if row is None:
            return None
        return {"id": row[0], "name": row[1], "is_admin": bool(row[2])}
