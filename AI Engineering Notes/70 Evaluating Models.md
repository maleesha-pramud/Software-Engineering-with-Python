---
title: Evaluating Models
tags: [ai-engineering, machine-learning, part-1]
aliases: [Evaluating Models, Confusion Matrix, Precision and Recall, Threshold, Data Leakage, Validation Set, Gradient Descent]
---

# Evaluating Models

← [[69 How Machines Learn]] · [[AI Engineering - Start Here|Home]] · **Next:** [[71 Embeddings and Similarity]] → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> See **where** a model is wrong, not just how often. You'll read a confusion matrix, choose between **precision** and **recall**, set a **threshold** on a **validation set**, and catch **data leakage**, the bug that makes a useless model look perfect. You'll also see how a model learns, by going downhill.

> [!bug] Incident Card · Pagebound Season 3
> **Two weeks after note 69.** The late-loan model is live, and it's "80% accurate". The head librarian isn't happy: *"Plenty of late books still got no reminder. And my colleague says she can make the model 100% accurate. Why don't we use hers?"*
>
> **Your job:** find out what the 80% hides, decide which mistakes matter more, and check that "100%" before anyone ships it.

## Lab 1 - Break It

*About 15 minutes.* Use your Season 3 folder from [[69 How Machines Learn]]. This note has a small helper file, so the labs can reuse note 69's model.

> [!example]- common.py (new)
> %% embed _tools/ai_labs/70/common.py %%
> ```python
> """Shared helpers for note 70: load data and train the depth-3 model from note 69."""
> import csv
> from sklearn.model_selection import train_test_split
> from sklearn.tree import DecisionTreeClassifier
>
> FEATURES = ["pages", "past_late", "days_allowed", "exam_season"]
>
> def load(name, features=FEATURES):
>     rows = list(csv.DictReader(open(name)))
>     return [[float(r[f]) for f in features] for r in rows], [int(r["late"]) for r in rows]
>
> def split(X, y):
>     return train_test_split(X, y, test_size=0.2, random_state=0)
>
> def note69_model():
>     X, y = load("loans.csv")
>     X_train, X_test, y_train, y_test = split(X, y)
>     model = DecisionTreeClassifier(max_depth=3, random_state=0).fit(X_train, y_train)
>     return model, X_test, y_test
> ```

### Step 1: where is the 80% model wrong?

> [!example]- confusion.py (new)
> %% embed _tools/ai_labs/70/confusion.py %%
> ```python
> """Lab 1, step 1: where is the 80% model wrong?"""
> from sklearn.metrics import confusion_matrix
> from common import note69_model
>
> model, X_test, y_test = note69_model()
> guess = model.predict(X_test)
> print(f"Accuracy: {model.score(X_test, y_test):.1%}\n")
>
> (tn, fp), (fn, tp) = confusion_matrix(y_test, guess)
> print("                 guessed on time   guessed late")
> print(f"really on time   {tn:>15}   {fp:>12}")
> print(f"really late      {fn:>15}   {tp:>12}\n")
>
> late = tp + fn
> print(f"Late loans in the test set: {late}")
> print(f"  caught (reminder sent):   {tp}")
> print(f"  missed (no reminder):     {fn}")
> print(f"Reminders sent to on-time members: {fp}")
> ```

```text
$ python confusion.py
Accuracy: 80.0%

                 guessed on time   guessed late
really on time               211             45
really late                   35            109

Late loans in the test set: 144
  caught (reminder sent):   109
  missed (no reminder):     35
Reminders sent to on-time members: 45
```

So 80% hides two different mistakes: **35 late loans got no reminder**, and **45 on-time members got one anyway**.

### Step 2: the "100%" model

The colleague joined the fines table into the data. A new feature, `fine_paid`, shows how much each member paid in fines for that loan.

> [!example]- leak.py (new)
> %% embed _tools/ai_labs/70/leak.py %%
> ```python
> """Lab 1, step 2: a teammate adds a 'great' new feature."""
> import csv, random
> from sklearn.tree import DecisionTreeClassifier
> from common import load, split, FEATURES
>
> # The teammate joins in the fines table. A fine is charged when a book
> # comes back late... which is exactly what we are trying to predict.
> random.seed(7)
> rows = list(csv.DictReader(open("loans.csv")))
> with open("loans_with_fines.csv", "w", newline="") as f:
>     w = csv.DictWriter(f, fieldnames=list(rows[0]) + ["fine_paid"])
>     w.writeheader()
>     for r in rows:
>         r["fine_paid"] = round(random.uniform(0.5, 5), 2) if r["late"] == "1" else 0
>         w.writerow(r)
>
> X, y = load("loans_with_fines.csv", FEATURES + ["fine_paid"])
> X_train, X_test, y_train, y_test = split(X, y)
> model = DecisionTreeClassifier(max_depth=3, random_state=0).fit(X_train, y_train)
> print(f"With fine_paid: test accuracy {model.score(X_test, y_test):.1%}")
> ```

```text
$ python leak.py
With fine_paid: test accuracy 100.0%
```

> [!bug] Too good to be true
> A fine is charged **because** the book came back late. When we send the reminder, the book hasn't come back yet, so there is no fine to look at. The model learned to read the answer, not to predict it. In real life it would be useless.

## The Big Idea

### The confusion matrix

A **confusion matrix** is a 2×2 table of guesses against the truth. It shows the four kinds of answer:

![[ai-confusion.svg]]

From it come two numbers that say much more than accuracy:

| Number | Question it answers | Our model |
|---|---|---|
| **Precision** | Of the reminders we sent, how many were needed? | 109 / (109 + 45) = **70.8%** |
| **Recall** | Of the late loans, how many did we catch? | 109 / (109 + 35) = **75.7%** |

You can't usually max out both. **Which mistake costs more** is a business question, not a math one. Here, a missed late book costs the library more than one extra email, so we care most about **recall**.

### The threshold

In [[69 How Machines Learn]], `predict_proba` gave a **chance** of being late. To turn a chance into yes or no, you pick a **threshold**: "send a reminder if the chance is at least 0.5". Lower the threshold and you catch more late loans (recall goes up), but you also send more needless emails (precision goes down).

### Leakage, and three piles

**Data leakage** means a feature carries information you won't have when you make the real prediction. It always looks great in testing and fails in real life. For every feature, ask: *"Will I know this at the moment I predict?"*

![[ai-leakage.svg]]

Choosing the threshold is another kind of peeking. If you choose it by looking at the test set, the test score becomes too hopeful (see note 69, practice 4). So split into **three piles**:

![[ai-three-piles.svg]]

### How does a model learn? It goes downhill

For the threshold lab we'll use **logistic regression**, a model that gives a smooth chance for every loan. Like most models, it learns by **gradient descent**: guess some weights, measure the error, see which way is downhill, take a step, and repeat. You can watch it with one weight:

> [!example]- downhill.py (new, optional)
> %% embed _tools/ai_labs/70/downhill.py %%
> ```python
> """How does a model 'learn'? Guess, measure the error, step downhill, repeat.
> One weight only: chance of late = sigmoid(w * (pages - 500) / 100)."""
> import csv, math
>
> rows = list(csv.DictReader(open("loans.csv")))
> xs = [(int(r["pages"]) - 500) / 100 for r in rows]
> ys = [int(r["late"]) for r in rows]
>
> def error(w):   # "log loss": small when confident and right, big when confident and wrong
>     total = 0
>     for x, y in zip(xs, ys):
>         p = 1 / (1 + math.exp(-w * x))
>         total -= y * math.log(p) + (1 - y) * math.log(1 - p)
>     return total / len(xs)
>
> w, step = 0.0, 0.5
> for i in range(8):
>     slope = (error(w + 0.001) - error(w - 0.001)) / 0.002   # which way is downhill?
>     print(f"step {i}: w = {w:.3f}, error = {error(w):.4f}")
>     w -= step * slope                                        # take a step that way
> ```

```text
$ python downhill.py
step 0: w = 0.000, error = 0.6931
step 1: w = 0.289, error = 0.5808
step 2: w = 0.395, error = 0.5643
step 3: w = 0.446, error = 0.5603
step 4: w = 0.473, error = 0.5591
step 5: w = 0.489, error = 0.5587
step 6: w = 0.498, error = 0.5586
step 7: w = 0.503, error = 0.5586
```

![[ai-downhill.svg]]

That's the **calculus** an AI engineer really needs: the **slope** says which way is downhill. An LLM learns the same way, with billions of weights instead of one.

## Lab 2 - Fix It

*About 15 minutes.* Drop the leaky feature, use three piles, and pick the threshold on the validation pile.

> [!example]- evaluate.py (new)
> %% embed _tools/ai_labs/70/evaluate.py %%
> ```python
> """Lab 2: measure what matters, pick a threshold on a validation set, test once."""
> from sklearn.metrics import precision_score, recall_score
> from sklearn.model_selection import train_test_split
> from sklearn.linear_model import LogisticRegression
> from common import load
>
> X, y = load("loans.csv")
> # Three piles now: 60% train, 20% validation (for choosing), 20% test (for the end).
> X_rest, X_test, y_rest, y_test = train_test_split(X, y, test_size=0.2, random_state=0)
> X_train, X_val, y_train, y_val = train_test_split(X_rest, y_rest, test_size=0.25,
>                                                   random_state=0)
> print(f"train {len(X_train)}, validation {len(X_val)}, test {len(X_test)}\n")
>
> # Logistic regression: gives a smooth chance between 0 and 1 for every loan.
> model = LogisticRegression(max_iter=1000).fit(X_train, y_train)
> print(f"Accuracy on validation: {model.score(X_val, y_val):.1%}\n")
> chance_val = model.predict_proba(X_val)[:, 1]
>
> print("threshold  precision  recall  reminders")
> for t in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:
>     guess = (chance_val >= t).astype(int)
>     print(f"{t:>9}  {precision_score(y_val, guess):>9.1%}  {recall_score(y_val, guess):>6.1%}"
>           f"  {guess.sum():>9}")
>
> THRESHOLD = 0.3   # the librarian's choice: catch most late loans
> guess = (model.predict_proba(X_test)[:, 1] >= THRESHOLD).astype(int)
> print(f"\nFinal check on the test set at {THRESHOLD}: "
>       f"precision {precision_score(y_test, guess):.1%}, "
>       f"recall {recall_score(y_test, guess):.1%}")
> ```

```text
$ python evaluate.py
train 1200, validation 400, test 400

Accuracy on validation: 83.0%

threshold  precision  recall  reminders
      0.2      57.6%   93.5%        224
      0.3      64.1%   90.6%        195
      0.4      67.3%   79.0%        162
      0.5      75.4%   75.4%        138
      0.6      79.3%   63.8%        111
      0.7      90.4%   54.3%         83

Final check on the test set at 0.3: precision 67.7%, recall 88.9%
```

![[ai-precision-recall.svg]]

You show this table to the librarian, and she picks **0.3**. It catches about 9 in 10 late loans, and about 2 in 3 reminders are needed. That's still **far fewer emails than reminding everyone**, which was the original complaint. The final test check (88.9% recall) agrees with the validation pile, so we trust it.

> [!tip] This is the same habit as in Phase 4
> In [[62 Scalability]] you measured before you optimized. Here you **measure the right thing** before you ship: the number that matches the business cost, checked on data you didn't choose with.

```bash
git add .
git commit -m "Evaluate with precision/recall; threshold 0.3 chosen on validation set"
```

```markdown
## 70 - "80% accurate" hid missed late books
- **What broke:** 35 of 144 late loans got no reminder; a "100%" model was leaking.
- **Why:** Accuracy mixes two mistakes; fine_paid is only known after the return.
- **Fix:** Logistic regression, threshold 0.3 chosen on a validation set. Test: recall 88.9%, precision 67.7%.
- **Rule:** for every feature, ask "will I know this when I predict?"
```

## Practice

**1. Which matters more?** For each, say whether you'd favour precision or recall: (a) a spam filter for a busy inbox, (b) a test that screens for a serious illness, (c) Pagebound's "you might like this book" suggestions.

> [!example]- Answer to question 1
> (a) **Precision**: marking a real email as spam is worse than letting a little spam in. (b) **Recall**: missing a sick person is far worse; a second test can check the positives. (c) **Precision**, mostly: a few great suggestions beat many poor ones.

**2. Compute it.** A model flags 50 loans as late. 40 of them really were late. There were 80 late loans in total. What are precision and recall?

> [!example]- Answer to question 2
> Precision = 40 / 50 = **80%**. Recall = 40 / 80 = **50%**.

**3. Spot the leak.** Predicting whether a member will renew their membership next month. Which feature leaks? (a) number of loans this year, (b) "renewal email opened", (c) "cancellation reason".

> [!example]- Answer to question 3
> **(c)** leaks: a cancellation reason only exists **after** someone decided not to renew. (b) is fine if the email was opened **before** the prediction date, and a leak if it is counted after it. (a) is fine.

**4. Why three piles?** Your friend says: "I tried 20 thresholds on the test set and picked the best. My test score is honest." Reply in two sentences.

> [!example]- Answer to question 4
> Picking the best of 20 on the test set means the test set helped choose, so its score is too hopeful. Choose on a validation set, then open the test set once.

**5. Roadmap exercise.** In `evaluate.py`, set `THRESHOLD = 0.5`. How many fewer reminders does the validation table predict, and what happens to recall?

> [!example]- Answer to question 5
> 138 reminders instead of 195, so **57 fewer**. Recall drops from 90.6% to 75.4%: about 15 more late loans in every 100 get no reminder.

## Can You Do This?

- [ ] Read a confusion matrix and name its four cells
- [ ] Compute precision and recall
- [ ] Choose which one matters for a business problem
- [ ] Pick a threshold on a validation set, and test once
- [ ] Spot data leakage by asking "will I know this when I predict?"
- [ ] Explain gradient descent as "step downhill"

## Summary

> [!success] Remember
> - **Accuracy hides which mistakes** you make. Look at the confusion matrix.
> - **Precision**: of the yeses, how many were right. **Recall**: of the real yeses, how many you found.
> - The **threshold** trades one for the other. The business picks it.
> - **Leakage**: a clue from the future. 100% is a warning, not a win.
> - **Three piles**: train to learn, validation to choose, test to check once.

**Next:** [[71 Embeddings and Similarity]]: turn books into numbers, and find "books like this".
