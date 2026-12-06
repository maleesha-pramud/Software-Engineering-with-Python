"""Each kind of item follows its own rule."""
from datetime import date, timedelta

import pytest

import audiobooks  # registers the audiobook kind
from loans import LoanService
from policies import LoanPolicy, register
from store import Store


class FakeNotifier:
    def loan_confirmed(self, member, book_id, loan_id):
        pass


@pytest.fixture
def service(tmp_path):
    store = Store(str(tmp_path / "test.db"))
    store.reset_demo()
    return LoanService(store, FakeNotifier())


def due_in(days):
    return (date.today() + timedelta(days=days)).isoformat()


def test_books_are_due_in_14_days(service):
    assert service.borrow(1, "sam")["due_on"] == due_in(14)


def test_dvds_are_due_in_7_days(service):
    assert service.borrow(3, "sam")["due_on"] == due_in(7)


def test_magazines_stay_in_the_library(service):
    assert service.borrow(4, "sam") == {"result": "not_for_loan"}


def test_audiobooks_are_due_in_21_days(service):
    assert service.borrow(5, "sam")["due_on"] == due_in(21)


def test_a_new_kind_needs_no_old_code_changed(service):
    class ToolPolicy(LoanPolicy):  # say the library starts lending tools
        loan_days = 3
    register("tool", ToolPolicy())
    with service.store.connect() as db:
        db.execute("INSERT INTO books (id, title, copies, available, kind) VALUES (6, 'Drill', 1, 1, 'tool')")
    assert service.borrow(6, "sam")["due_on"] == due_in(3)
