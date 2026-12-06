"""The borrowing rules. It asks the kind's policy, instead of an if/elif chain."""
import sys
from datetime import date, timedelta

from policies import POLICIES


class LoanService:
    def __init__(self, store, notifier):
        self.store = store
        self.notifier = notifier

    def borrow(self, book_id, member):
        kind = self.store.book_kind(book_id)
        if kind is None:
            return {"result": "no_such_book"}
        policy = POLICIES.get(kind)
        if policy is None or not policy.can_borrow:  # unknown kinds are refused, safely
            return {"result": "not_for_loan"}
        due_on = (date.today() + timedelta(days=policy.loan_days)).isoformat()
        result = self.store.borrow(book_id, member, due_on)
        if result["result"] == "ok":
            try:
                self.notifier.loan_confirmed(member, book_id, result["loan_id"])
            except OSError as error:  # The mail server is down. The loan still stands.
                print(f"Could not tell {member} about loan {result['loan_id']}: {error}",
                      file=sys.stderr)
        return result
