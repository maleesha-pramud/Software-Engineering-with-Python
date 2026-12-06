"""How does a model 'learn'? Guess, measure the error, step downhill, repeat.
One weight only: chance of late = sigmoid(w * (pages - 500) / 100)."""
import csv, math

rows = list(csv.DictReader(open("loans.csv")))
xs = [(int(r["pages"]) - 500) / 100 for r in rows]
ys = [int(r["late"]) for r in rows]

def error(w):   # "log loss": small when confident and right, big when confident and wrong
    total = 0
    for x, y in zip(xs, ys):
        p = 1 / (1 + math.exp(-w * x))
        total -= y * math.log(p) + (1 - y) * math.log(1 - p)
    return total / len(xs)

w, step = 0.0, 0.5
for i in range(8):
    slope = (error(w + 0.001) - error(w - 0.001)) / 0.002   # which way is downhill?
    print(f"step {i}: w = {w:.3f}, error = {error(w):.4f}")
    w -= step * slope                                        # take a step that way
