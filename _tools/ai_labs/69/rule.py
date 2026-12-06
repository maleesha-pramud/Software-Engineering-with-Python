"""Lab 1, step 1: guess late returns with rules written by hand."""
import csv

def guess_late(loan):
    # Our librarian's hunch: big books and members who were late before.
    return int(loan["pages"]) > 500 or int(loan["past_late"]) >= 2

loans = list(csv.DictReader(open("loans.csv")))
right = sum(guess_late(l) == (l["late"] == "1") for l in loans)
print(f"Hand-written rule: {right} of {len(loans)} right = {right / len(loans):.1%}")

always_on_time = sum(l["late"] == "0" for l in loans)
print(f"Always guess 'on time': {always_on_time / len(loans):.1%}")
