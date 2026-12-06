import sqlite3
import time
from contextlib import contextmanager

from auth import check_password, hash_password


class Store:
    def __init__(self, path="pagebound.db"):
        self.path = path

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.execute("PRAGMA foreign_keys = ON")  # SQLite: off by default, for every new connection
        try:
            with db:  # Save on success, undo on error
                yield db
        finally:
            db.close()

    def reset_demo(self):
        """Wipe everything and add fresh demo data."""
        with self.connect() as db:
            db.executescript("""
                DROP TABLE IF EXISTS loans;
                DROP TABLE IF EXISTS books;
                DROP TABLE IF EXISTS users;
                CREATE TABLE books (
                    id        INTEGER PRIMARY KEY,
                    title     TEXT NOT NULL,
                    copies    INTEGER NOT NULL CHECK (copies >= 0),
                    available INTEGER NOT NULL CHECK (available BETWEEN 0 AND copies),
                    kind      TEXT NOT NULL DEFAULT 'book'
                );
                CREATE TABLE loans (
                    id       INTEGER PRIMARY KEY,
                    book_id  INTEGER NOT NULL REFERENCES books(id),
                    member   TEXT NOT NULL CHECK (member <> ''),
                    returned INTEGER NOT NULL DEFAULT 0 CHECK (returned IN (0, 1)),
                    due_on   TEXT
                );
                -- The two busiest questions: "this member's open loans" and "this book's open loans"
                CREATE INDEX loans_by_member ON loans (member, returned);
                CREATE INDEX loans_by_book ON loans (book_id, returned);
                CREATE TABLE users (
                    id            INTEGER PRIMARY KEY,
                    name          TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    is_admin      INTEGER NOT NULL DEFAULT 0
                );
                INSERT INTO books (id, title, copies, available, kind) VALUES
                    (1, 'Dune', 3, 3, 'book'), (2, 'Emma', 5, 5, 'book'), (3, 'Dune (film)', 2, 2, 'dvd'),
                    (4, 'National Geographic', 1, 1, 'magazine'), (5, 'Dune (audiobook)', 2, 2, 'audiobook');
            """)
            users = [(1, "admin", "Tr0ub4dor&3", 1), (2, "sam", "pass123", 0), (3, "alex", "alex2009", 0)]
            db.executemany("INSERT INTO users VALUES (?, ?, ?, ?)",
                           [(i, name, hash_password(pw), admin) for i, name, pw, admin in users])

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

    def borrow(self, book_id, member, due_on=None):
        with self.connect() as db:
            # One atomic step: take a copy only if one is left. The database locks the row,
            # so this is safe across threads AND processes.
            taken = db.execute(
                "UPDATE books SET available = available - 1 WHERE id = ? AND available > 0", (book_id,)
            ).rowcount
            if taken == 0:
                exists = db.execute("SELECT 1 FROM books WHERE id = ?", (book_id,)).fetchone()
                return {"result": "none_left" if exists else "no_such_book"}
            time.sleep(0.01)  # Pretend: check the member's fines, and so on
            cursor = db.execute(
                "INSERT INTO loans (book_id, member, due_on) VALUES (?, ?, ?)", (book_id, member, due_on)
            )
            return {"result": "ok", "loan_id": cursor.lastrowid, "due_on": due_on}  # saved together

    def book_kind(self, book_id):
        with self.connect() as db:
            row = db.execute("SELECT kind FROM books WHERE id = ?", (book_id,)).fetchone()
        return row[0] if row else None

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

    def member_loans(self, member):
        """The open loans of one member."""
        with self.connect() as db:
            rows = db.execute(
                "SELECT loans.id, books.title, loans.due_on FROM loans JOIN books ON books.id = loans.book_id"
                " WHERE loans.member = ? AND loans.returned = 0 ORDER BY loans.id", (member,)
            ).fetchall()
        return [{"loan_id": r[0], "title": r[1], "due_on": r[2]} for r in rows]

    def find_books(self, text, limit, offset):
        """One page of matching books, and how many match in total."""
        with self.connect() as db:
            pattern = f"%{text}%"
            total = db.execute("SELECT COUNT(*) FROM books WHERE title LIKE ?", (pattern,)).fetchone()[0]
            rows = db.execute(
                "SELECT id, title, available, kind FROM books WHERE title LIKE ? ORDER BY id LIMIT ? OFFSET ?",
                (pattern, limit, offset),
            ).fetchall()
        items = [{"id": r[0], "title": r[1], "available": r[2], "kind": r[3]} for r in rows]
        return items, total

    def search(self, text):
        with self.connect() as db:
            sql = "SELECT id, title, available FROM books WHERE title LIKE ?"
            return [list(row) for row in db.execute(sql, (f"%{text}%",)).fetchall()]

    def login(self, name, password):
        with self.connect() as db:
            sql = "SELECT id, name, is_admin, password_hash FROM users WHERE name = ?"
            row = db.execute(sql, (name,)).fetchone()
        if row is None or not check_password(password, row[3]):
            return None  # Same answer for "no such user" and "wrong password"
        return {"id": row[0], "name": row[1], "is_admin": bool(row[2])}
