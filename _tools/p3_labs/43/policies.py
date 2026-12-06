"""Loan rules per kind of item. Each kind is a small class: the Strategy pattern."""


class LoanPolicy:
    loan_days = 14       # the default rule
    can_borrow = True


class BookPolicy(LoanPolicy):
    pass


class DvdPolicy(LoanPolicy):
    loan_days = 7


class MagazinePolicy(LoanPolicy):
    can_borrow = False   # read it in the library


POLICIES = {"book": BookPolicy(), "dvd": DvdPolicy(), "magazine": MagazinePolicy()}


def register(kind, policy):
    """Add a new kind of item without editing anything above."""
    POLICIES[kind] = policy
