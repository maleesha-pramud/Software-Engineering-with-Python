"""A new kind of item, in its own file. Nothing else had to change."""
from policies import LoanPolicy, register


class AudiobookPolicy(LoanPolicy):
    loan_days = 21


register("audiobook", AudiobookPolicy())
