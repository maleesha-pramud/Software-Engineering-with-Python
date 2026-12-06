---
title: How Machines Learn
tags: [ai-engineering, machine-learning, part-1]
aliases: [How Machines Learn, Machine Learning Basics, Training a Model, Overfitting, Train Test Split, Features and Labels]
---

# How Machines Learn

← [[Pagebound - Season 3]] · [[AI Engineering - Start Here|Home]] · **Next:** 70 Evaluating Models (coming after the pilot) → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Explain how a computer can learn rules from examples. You'll train your first model, catch it **memorizing** instead of learning, and fix that with a **test set** and a **simpler model**. Pagebound will then predict which loans will come back late, and beat both a librarian's hunch and a lazy guess.

> [!bug] Incident Card · Pagebound Season 3
> **Friday, 17:30.** Since note 58, Pagebound sends a reminder email to **every** member two days before a book is due. That's 2,000 emails a month. Today a member writes: *"I have never been late in my life. Please stop nagging me."* Ten more members unsubscribe.
>
> The head librarian asks: *"Can we remind only the people who are likely to be late?"* She has a hunch: big books, and people who were late before.
>
> **Your job:** turn the hunch into code, measure it, then let the computer find a better rule from the past loans.

## Lab 1 - Break It

*About 15 minutes.* You need the Season 3 folder from [[Pagebound - Season 3]], with the data made by `python seed_ai.py`. Install the machine learning library once:

```bash
python -m pip install scikit-learn
```

Look at the data first. Each row is one past loan. The last column is the answer we want to predict.

```text
pages,past_late,days_allowed,exam_season,late
754,0,21,1,1
204,0,14,0,1
195,0,14,0,0
```

`past_late` is how many times this member was late before. `exam_season` is 1 during exam weeks. `late` is 1 if the book came back late.

### Step 1: the librarian's hunch, as code

This is normal programming, as in Phase 1: **you** write the rule.

> [!example]- rule.py (new)
> %% embed _tools/ai_labs/69/rule.py %%
> ```python
> """Lab 1, step 1: guess late returns with rules written by hand."""
> import csv
>
> def guess_late(loan):
>     # Our librarian's hunch: big books and members who were late before.
>     return int(loan["pages"]) > 500 or int(loan["past_late"]) >= 2
>
> loans = list(csv.DictReader(open("loans.csv")))
> right = sum(guess_late(l) == (l["late"] == "1") for l in loans)
> print(f"Hand-written rule: {right} of {len(loans)} right = {right / len(loans):.1%}")
>
> always_on_time = sum(l["late"] == "0" for l in loans)
> print(f"Always guess 'on time': {always_on_time / len(loans):.1%}")
> ```

```text
$ python rule.py
Hand-written rule: 1428 of 2000 right = 71.4%
Always guess 'on time': 63.6%
```

The second line is important. A program that **always** says "on time" is already right 63.6% of the time, because most people are on time. That lazy guess is called the **baseline**. Any rule must beat it, or it's useless. The hunch beats it, but not by much. And where did "500 pages" come from? Someone guessed.

### Step 2: let the computer find the rules

Now try **machine learning**: give the computer the examples *and* the answers, and let it find the rules. We use a **decision tree**, a model that learns a list of yes/no questions.

> [!example]- memorize.py (new)
> %% embed _tools/ai_labs/69/memorize.py %%
> ```python
> """Lab 1, step 2: let the computer learn the rules... and test it the wrong way."""
> import csv
> from sklearn.tree import DecisionTreeClassifier
>
> FEATURES = ["pages", "past_late", "days_allowed", "exam_season"]
>
> def load(name):
>     rows = list(csv.DictReader(open(name)))
>     X = [[int(r[f]) for f in FEATURES] for r in rows]   # the clues
>     y = [int(r["late"]) for r in rows]                   # the answers
>     return X, y
>
> X, y = load("loans.csv")
> model = DecisionTreeClassifier(random_state=0)   # no limits at all
> model.fit(X, y)                                  # learn from 2,000 examples
>
> print(f"Score on the loans it learned from: {model.score(X, y):.1%}")
>
> X_new, y_new = load("new_loans.csv")
> print(f"Score on this month's new loans:    {model.score(X_new, y_new):.1%}")
> print(f"Tree size: {model.get_n_leaves()} leaves, {model.get_depth()} levels deep")
> ```

```text
$ python memorize.py
Score on the loans it learned from: 96.0%
Score on this month's new loans:    74.2%
Tree size: 539 leaves, 24 levels deep
```

> [!bug] You just saw the problem
> 96% looked amazing. But on loans it had **never seen**, it dropped to 74.2%. The tree grew 539 leaves, about one for every four loans. It didn't learn the pattern. It **memorized the answers**, like a student who learns last year's exam by heart and then fails a new one.

## The Big Idea

### Normal code vs machine learning

![[ai-rules-vs-learning.svg]]

In normal programming, you write the rules. In **machine learning (ML)**, you give the computer **examples with answers**, and it writes the rules. The result is called a **model**. A model is just a function, like the ones in [[04 Functions and Scope]]: clues go in, a guess comes out.

Some words you'll use from now on:

| Word | Meaning | In our lab |
|---|---|---|
| **Feature** | one clue about an example | `pages`, `past_late` |
| **Label** | the right answer for an example | `late` (0 or 1) |
| **Training** | letting the model find a pattern (`fit`) | `model.fit(X, y)` |
| **Prediction** | the model's guess for a new example | `model.predict(...)` |
| **Baseline** | the simplest possible guess, to beat | always "on time" |

### Overfitting: memorizing instead of learning

A model that does great on its training examples and badly on new ones is **overfitting**. Real data has **noise**: two loans with the same clues can end differently, because life is random. A model with no limits learns the noise too.

The fix has two parts:

1. **Never grade the model on the examples it learned from.** Keep some in a drawer.
2. **Keep the model simple enough** that it can't memorize.

![[ai-train-test.svg]]

The examples in the drawer are the **test set**. The rest is the **training set**. The test score is your honest guess of how the model will do in real life.

> [!tip] You've seen this idea before
> In [[11 Unit Testing Basics]], a test that only checks the exact case you coded is weak. The test set is the same idea: it checks cases the model was **not** built around.

## Lab 2 - Fix It

*About 15 minutes.* Now split the data, compare with the baseline, and try trees of different sizes. `max_depth` limits how many questions in a row the tree may ask.

> [!example]- train.py (new)
> %% embed _tools/ai_labs/69/train.py %%
> ```python
> """Lab 2: hold back a test set, beat a baseline, and keep the model simple."""
> import csv
> from sklearn.dummy import DummyClassifier
> from sklearn.model_selection import train_test_split
> from sklearn.tree import DecisionTreeClassifier, export_text
>
> FEATURES = ["pages", "past_late", "days_allowed", "exam_season"]
>
> def load(name):
>     rows = list(csv.DictReader(open(name)))
>     return [[int(r[f]) for f in FEATURES] for r in rows], [int(r["late"]) for r in rows]
>
> X, y = load("loans.csv")
> # Put 20% away in a drawer. The model never trains on it.
> X_train, X_test, y_train, y_test = train_test_split(
>     X, y, test_size=0.2, random_state=0)
> print(f"Train: {len(X_train)} loans, test: {len(X_test)} loans\n")
>
> baseline = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
> print(f"Baseline (always 'on time'): test {baseline.score(X_test, y_test):.1%}\n")
>
> print("depth  train   test")
> for depth in [1, 2, 3, 4, 6, 8, 12, None]:
>     m = DecisionTreeClassifier(max_depth=depth, random_state=0).fit(X_train, y_train)
>     print(f"{str(depth):>5}  {m.score(X_train, y_train):.1%}  {m.score(X_test, y_test):.1%}")
>
> # Pick a simple tree, then check it ONCE on data from a new month.
> model = DecisionTreeClassifier(max_depth=3, random_state=0).fit(X_train, y_train)
> X_new, y_new = load("new_loans.csv")
> print(f"\nChosen depth 3. New month: {model.score(X_new, y_new):.1%}\n")
> print(export_text(model, feature_names=FEATURES))
>
> loan = [[820, 2, 14, 1]]   # a big book, a member late twice, exam season
> chance = model.predict_proba(loan)[0][1]
> print(f"Chance this loan is late: {chance:.0%}")
> ```

```text
$ python train.py
Train: 1600 loans, test: 400 loans

Baseline (always 'on time'): test 64.0%

depth  train   test
    1  75.2%  73.0%
    2  75.2%  73.0%
    3  78.0%  80.0%
    4  78.9%  79.2%
    6  82.9%  81.5%
    8  85.6%  78.8%
   12  92.9%  76.2%
 None  96.6%  74.5%

Chosen depth 3. New month: 77.2%
```

Read the two columns together. This picture is the same table:

![[ai-overfit-chart.svg]]

- As the tree gets deeper, the **train** score always goes up.
- The **test** score goes up, then **comes down** after depth 6. That's the memorizing zone.
- Depth 6 is a little better than depth 3 (81.5% vs 80.0%). We still choose **depth 3**: almost as good, much simpler, and easy to explain to the librarian. On next month's loans it scores **77.2%**. The baseline for that month is 60.4%.

> [!example]- The rest of the output: the tree's own rules
> ```text
> |--- pages <= 578.00
> |   |--- pages <= 411.50
> |   |   |--- past_late <= 1.50
> |   |   |   |--- class: 0
> |   |   |--- past_late >  1.50
> |   |   |   |--- class: 0
> |   |--- pages >  411.50
> |   |   |--- exam_season <= 0.50
> |   |   |   |--- class: 0
> |   |   |--- exam_season >  0.50
> |   |   |   |--- class: 1
> |--- pages >  578.00
> |   |--- past_late <= 0.50
> |   |   |--- pages <= 681.50
> |   |   |   |--- class: 0
> |   |   |--- pages >  681.50
> |   |   |   |--- class: 1
> |   |--- past_late >  0.50
> |   |   |--- pages <= 742.00
> |   |   |   |--- class: 1
> |   |   |--- pages >  742.00
> |   |   |   |--- class: 1
>
> Chance this loan is late: 92%
> ```
> Some questions end in the same answer on both sides (for example `pages <= 742`). The tree split there because the **chance** changed, even though the yes/no answer didn't.

Here is that tree, drawn as plain rules:

![[ai-decision-tree.svg]]

Compare it with the librarian's hunch. She was half right: big books matter. But the tree found the real cut-off (578 pages, not 500), and it found **exam season**, which nobody had mentioned.

The last line gives a **chance**, not just yes or no: this loan is 92% likely to be late. That's useful. Pagebound can now remind only loans above, say, 50%, and stop nagging the members who are always on time.

```bash
git add .
git commit -m "Predict late loans with a depth-3 decision tree"
```

```markdown
## 69 - Reminders went to everyone
- **What broke:** 2,000 reminder emails a month; on-time members unsubscribed.
- **Why:** We had no way to tell likely-late loans from the rest.
- **Fix:** A depth-3 decision tree trained on 1,600 past loans. Test 80.0%, new month 77.2% (baselines 64.0% and 60.4%).
- **Watch out:** a model with no depth limit scored 96% on its own data and 74% on new data.
```

## Practice

**1. Name the parts.** A music app predicts whether you'll skip a song. It uses song length, genre, and how many songs you skipped today. Name the features, the label, and a sensible baseline.

> [!example]- Answer to question 1
> **Features:** song length, genre, songs skipped today. **Label:** skipped (yes or no). **Baseline:** always guess the most common answer. If most songs are not skipped, the baseline is "never skips".

**2. Too good to be true.** A classmate's model scores 99.8% on its training data. What is your first question?

> [!example]- Answer to question 2
> *"What does it score on data it never saw?"* A near-perfect training score often means memorizing. Only the test score tells you if it learned the pattern.

**3. Read the table.** In Lab 2, why not pick depth 12? Its train score is 92.9%.

> [!example]- Answer to question 3
> Its **test** score is only 76.2%, lower than depth 3's 80.0%. The extra depth learned noise from the training loans. The train score is not the one that counts.

**4. Peeking.** Someone tries 50 different depths, and picks the one with the best **test** score. Is that test score still honest? Why?

> [!example]- Answer to question 4
> Not fully. By choosing *because* of the test score, they let the test set shape the model. The score is now a bit too hopeful. That's why the lab checks the **new month** only once, at the end. Note 70 adds a proper fix: a separate **validation set**.

**5. Roadmap exercise.** Remove `exam_season` from `FEATURES` in `train.py` and run it again. What happens to the depth-3 test score, and what does that tell you?

> [!example]- Answer to question 5
> The depth-3 test score drops from **80.0% to 78.2%**, and deeper trees lose even more (depth 6: 81.5% to 75.5%). The model lost a real clue: in our data, exam season raises the chance of being late. Lesson: a model can only learn from the clues you give it. Choosing good features (**feature engineering**) often matters more than choosing the algorithm.

## Can You Do This?

- [ ] Explain the difference between normal programming and machine learning
- [ ] Name the features and the label in a new problem
- [ ] Say what a baseline is, and why every model must beat it
- [ ] Split data into a training set and a test set
- [ ] Spot overfitting from a train score and a test score
- [ ] Explain why a simpler model can be the better choice

## Summary

> [!success] Remember
> - **Machine learning** finds rules from examples with answers. The result is a **model**: a function that guesses.
> - Always compare with a **baseline**. "Always on time" was already 63.6% right.
> - **Never grade a model on the examples it learned from.** Keep a test set in the drawer.
> - **Overfitting** = memorizing. Train score up, test score down.
> - Prefer the **simplest model** that's nearly as good. It's easier to explain and to trust.

**Next:** 70 Evaluating Models (after the pilot): why accuracy can lie, and what to measure instead.
