"""LoanService with fake notifiers: no mail server needed, and each test takes milliseconds."""
import pytest

from loans import LoanService
from store import Store


class FakeNotifier:
    def __init__(self):
        self.sent = []

    def loan_confirmed(self, member, book_id, loan_id):
        self.sent.append((member, book_id, loan_id))


class BrokenNotifier:
    def loan_confirmed(self, member, book_id, loan_id):
        raise ConnectionRefusedError("the mail server is down")


@pytest.fixture
def store(tmp_path):
    s = Store(str(tmp_path / "test.db"))
    s.reset_demo()
    return s


def test_a_loan_sends_one_confirmation(store):
    notifier = FakeNotifier()
    result = LoanService(store, notifier).borrow(1, "sam")
    assert notifier.sent == [("sam", 1, result["loan_id"])]


def test_no_copy_left_sends_nothing(store):
    notifier = FakeNotifier()
    service = LoanService(store, notifier)
    for member in ["a", "b", "c"]:
        service.borrow(1, member)
    assert service.borrow(1, "d") == {"result": "none_left"}
    assert len(notifier.sent) == 3


def test_a_broken_mail_server_does_not_undo_the_loan(store):
    result = LoanService(store, BrokenNotifier()).borrow(1, "sam")
    assert result["result"] == "ok"
    assert store.get_book(1)["available"] == 2
