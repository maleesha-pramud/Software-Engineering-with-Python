"""Tests for returning a book, against a real (temporary) database file."""
import pytest

from store import Store


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "test.db"))
    s.reset_demo()
    return s


def test_return_puts_the_copy_back(store):
    loan = store.borrow(1, "sam")
    assert store.return_book(loan["loan_id"]) == {"result": "returned"}
    assert store.get_book(1)["available"] == 3


def test_cannot_return_the_same_loan_twice(store):
    loan = store.borrow(1, "sam")
    store.return_book(loan["loan_id"])
    assert store.return_book(loan["loan_id"]) == {"result": "no_such_loan"}
    assert store.get_book(1)["available"] == 3


def test_unknown_loan_is_refused(store):
    assert store.return_book(999) == {"result": "no_such_loan"}


def test_open_loans_count_drops_after_return(store):
    loan = store.borrow(1, "sam")
    store.return_book(loan["loan_id"])
    assert store.get_book(1)["loans"] == 0
