"""Lab 1, step 2: a teammate adds a 'great' new feature."""
import csv, random
from sklearn.tree import DecisionTreeClassifier
from common import load, split, FEATURES

# The teammate joins in the fines table. A fine is charged when a book
# comes back late... which is exactly what we are trying to predict.
random.seed(7)
rows = list(csv.DictReader(open("loans.csv")))
with open("loans_with_fines.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]) + ["fine_paid"])
    w.writeheader()
    for r in rows:
        r["fine_paid"] = round(random.uniform(0.5, 5), 2) if r["late"] == "1" else 0
        w.writerow(r)

X, y = load("loans_with_fines.csv", FEATURES + ["fine_paid"])
X_train, X_test, y_train, y_test = split(X, y)
model = DecisionTreeClassifier(max_depth=3, random_state=0).fit(X_train, y_train)
print(f"With fine_paid: test accuracy {model.score(X_test, y_test):.1%}")
