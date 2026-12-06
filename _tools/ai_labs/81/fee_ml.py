"""Lab 1: a teammate trained a model to predict late fees from 2,000 past records."""
import random
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from fees import late_fee

rng = random.Random(42)


def records(n, fee=late_fee):
    rows = [(min(90, int(rng.expovariate(1 / 12))), rng.random() < 0.2) for _ in range(n)]
    return [[d, int(c)] for d, c in rows], [fee(d, c) for d, c in rows]


X, y = records(2000)
X_test, y_test = records(500)
for name, model in [("linear regression", LinearRegression()),
                    ("decision tree, depth 3", DecisionTreeRegressor(max_depth=3)),
                    ("decision tree, no limit", DecisionTreeRegressor(random_state=0))]:
    model.fit(X, y)
    errors = [abs(round(p) - t) for p, t in zip(model.predict(X_test), y_test)]
    exact = sum(e == 0 for e in errors) / len(errors)
    print(f"{name:<25} exact to the cent: {exact:5.1%}   worst error: {max(errors)/100:5.2f} dollars")

print("\nNext month the fee goes up to 25 cents a day. The rule is one line to change.")
new_rule = lambda d, c: 0 if c or d <= 0 else min(d * 25, 500)
X_new, y_new = records(500, fee=new_rule)
exact = sum(round(p) == t for p, t in zip(model.predict(X_new), y_new)) / len(y_new)
print(f"Best model on the new rule: exact to the cent: {exact:.1%}"
      " (it needs months of new records to catch up)")
