"""Lab 2: measure what matters, pick a threshold on a validation set, test once."""
from sklearn.metrics import precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from common import load

X, y = load("loans.csv")
# Three piles now: 60% train, 20% validation (for choosing), 20% test (for the end).
X_rest, X_test, y_rest, y_test = train_test_split(X, y, test_size=0.2, random_state=0)
X_train, X_val, y_train, y_val = train_test_split(X_rest, y_rest, test_size=0.25,
                                                  random_state=0)
print(f"train {len(X_train)}, validation {len(X_val)}, test {len(X_test)}\n")

# Logistic regression: gives a smooth chance between 0 and 1 for every loan.
model = LogisticRegression(max_iter=1000).fit(X_train, y_train)
print(f"Accuracy on validation: {model.score(X_val, y_val):.1%}\n")
chance_val = model.predict_proba(X_val)[:, 1]

print("threshold  precision  recall  reminders")
for t in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:
    guess = (chance_val >= t).astype(int)
    print(f"{t:>9}  {precision_score(y_val, guess):>9.1%}  {recall_score(y_val, guess):>6.1%}"
          f"  {guess.sum():>9}")

THRESHOLD = 0.3   # the librarian's choice: catch most late loans
guess = (model.predict_proba(X_test)[:, 1] >= THRESHOLD).astype(int)
print(f"\nFinal check on the test set at {THRESHOLD}: "
      f"precision {precision_score(y_test, guess):.1%}, "
      f"recall {recall_score(y_test, guess):.1%}")
