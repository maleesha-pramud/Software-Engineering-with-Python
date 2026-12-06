"""Make the Season 3 data files. Usage: python seed_ai.py

loans.csv      2,000 past loans (last year), with the answer: was it late?
new_loans.csv    500 loans from this month, also with the answer
The numbers are made up, but follow a hidden pattern, like real life does.
"""
import csv, math, random

random.seed(42)

def make_loan():
    pages = random.randint(100, 900)
    past_late = min(5, int(random.expovariate(1.2)))  # most members: 0 or 1
    days_allowed = random.choice([14, 21])
    exam_season = 1 if random.random() < 0.25 else 0
    # The hidden pattern. The model never sees this formula, only examples.
    score = (-3.0 + 0.008 * (pages - 300) + 1.3 * past_late
             + 1.6 * exam_season - 0.15 * (days_allowed - 14))
    late = 1 if random.random() < 1 / (1 + math.exp(-score)) else 0
    return [pages, past_late, days_allowed, exam_season, late]

def write(name, n):
    with open(name, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pages", "past_late", "days_allowed", "exam_season", "late"])
        for _ in range(n):
            w.writerow(make_loan())
    print(f"wrote {n} rows to {name}")

write("loans.csv", 2000)
write("new_loans.csv", 500)
