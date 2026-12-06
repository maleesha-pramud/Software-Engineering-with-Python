"""The borrowing rules, in one place. It doesn't know HOW members are told: it's given a notifier."""
import sys


class LoanService:
    def __init__(self, store, notifier):
        self.store = store          # knows how to save loans
        self.notifier = notifier    # knows how to tell the member

    def borrow(self, book_id, member):
        result = self.store.borrow(book_id, member)
        if result["result"] == "ok":
            try:
                self.notifier.loan_confirmed(member, book_id, result["loan_id"])
            except OSError as error:  # The mail server is down. The loan still stands.
                print(f"Could not tell {member} about loan {result['loan_id']}: {error}",
                      file=sys.stderr)
        return result
