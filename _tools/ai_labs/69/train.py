"""Lab 2: hold back a test set, beat a baseline, and keep the model simple."""
import csv
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier, export_text

FEATURES = ["pages", "past_late", "days_allowed", "exam_season"]

def load(name):
    rows = list(csv.DictReader(open(name)))
    return [[int(r[f]) for f in FEATURES] for r in rows], [int(r["late"]) for r in rows]

X, y = load("loans.csv")
# Put 20% away in a drawer. The model never trains on it.
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=0)
print(f"Train: {len(X_train)} loans, test: {len(X_test)} loans\n")

baseline = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
print(f"Baseline (always 'on time'): test {baseline.score(X_test, y_test):.1%}\n")

print("depth  train   test")
for depth in [1, 2, 3, 4, 6, 8, 12, None]:
    m = DecisionTreeClassifier(max_depth=depth, random_state=0).fit(X_train, y_train)
    print(f"{str(depth):>5}  {m.score(X_train, y_train):.1%}  {m.score(X_test, y_test):.1%}")

# Pick a simple tree, then check it ONCE on data from a new month.
model = DecisionTreeClassifier(max_depth=3, random_state=0).fit(X_train, y_train)
X_new, y_new = load("new_loans.csv")
print(f"\nChosen depth 3. New month: {model.score(X_new, y_new):.1%}\n")
print(export_text(model, feature_names=FEATURES))

loan = [[820, 2, 14, 1]]   # a big book, a member late twice, exam season
chance = model.predict_proba(loan)[0][1]
print(f"Chance this loan is late: {chance:.0%}")
