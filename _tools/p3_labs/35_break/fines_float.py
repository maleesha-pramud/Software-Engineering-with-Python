"""Lab 1: the fines code a teammate wrote. Money as floats."""
FINE_PER_DAY = 0.10            # 10 cents a day


def fine(days_late):
    return days_late * FINE_PER_DAY


def all_paid(owed, paid):
    return owed - paid == 0    # nothing left to pay?


owed = fine(3)
print("Sam was 3 days late. Fine:", owed)
print("Sam pays 0.30. All paid?", all_paid(owed, 0.30))
total = 0
for day in range(10):          # add up ten 10-cent fines, one at a time
    total += fine(1)
print("Ten fines of 10 cents add up to:", total)
