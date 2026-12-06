import sqlite3

import pytest

from store import Store


@pytest.fixture
def store(tmp_path):
    store = Store(str(tmp_path / "test.db"))
    store.reset_demo()
    store.borrow(2, "alex")
    return store


@pytest.mark.parametrize("sql", [
    "INSERT INTO loans (book_id, member) VALUES (999, 'sam')",  # no such book
    "INSERT INTO loans (book_id, member) VALUES (1, NULL)",     # no member
    "INSERT INTO loans (book_id, member) VALUES (1, '')",       # empty member
    "UPDATE books SET available = -1 WHERE id = 1",             # below zero
    "UPDATE books SET available = 7 WHERE id = 2",              # more than the copies
    "DELETE FROM books WHERE id = 2",                           # Alex still has it
    "INSERT INTO users (name, password_hash) VALUES ('sam', 'x')",  # two sams
])
def test_the_database_refuses_bad_data(store, sql):
    with pytest.raises(sqlite3.IntegrityError):
        with store.connect() as db:
            db.execute(sql)


def test_good_changes_still_work(store):
    assert store.borrow(1, "sam")["result"] == "ok"
    assert store.return_book(1)["result"] == "returned"
    assert store.member_loans("alex") == []  # loan 1 was Alex's Emma, now returned
