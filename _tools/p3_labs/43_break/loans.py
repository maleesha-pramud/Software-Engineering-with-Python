"""The borrowing rules, now with different kinds of item."""
import sys
from datetime import date, timedelta


def can_borrow(kind):
    return kind in ("book", "dvd", "audiobook")  # magazines stay in the library


def loan_days(kind):
    if kind == "book":
        return 14
    elif kind == "dvd":
        return 7
    raise ValueError(f"unknown kind: {kind}")


class LoanService:
    def __init__(self, store, notifier):
        self.store = store
        self.notifier = notifier

    def borrow(self, book_id, member):
        kind = self.store.book_kind(book_id)
        if kind is None:
            return {"result": "no_such_book"}
        if not can_borrow(kind):
            return {"result": "not_for_loan"}
        due_on = (date.today() + timedelta(days=loan_days(kind))).isoformat()
        result = self.store.borrow(book_id, member, due_on)
        if result["result"] == "ok":
            try:
                self.notifier.loan_confirmed(member, book_id, result["loan_id"])
            except OSError as error:  # The mail server is down. The loan still stands.
                print(f"Could not tell {member} about loan {result['loan_id']}: {error}",
                      file=sys.stderr)
        return result
