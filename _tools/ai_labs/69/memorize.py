"""Lab 1, step 2: let the computer learn the rules... and test it the wrong way."""
import csv
from sklearn.tree import DecisionTreeClassifier

FEATURES = ["pages", "past_late", "days_allowed", "exam_season"]

def load(name):
    rows = list(csv.DictReader(open(name)))
    X = [[int(r[f]) for f in FEATURES] for r in rows]   # the clues
    y = [int(r["late"]) for r in rows]                   # the answers
    return X, y

X, y = load("loans.csv")
model = DecisionTreeClassifier(random_state=0)   # no limits at all
model.fit(X, y)                                  # learn from 2,000 examples

print(f"Score on the loans it learned from: {model.score(X, y):.1%}")

X_new, y_new = load("new_loans.csv")
print(f"Score on this month's new loans:    {model.score(X_new, y_new):.1%}")
print(f"Tree size: {model.get_n_leaves()} leaves, {model.get_depth()} levels deep")
