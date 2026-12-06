"""Lab 2: the same story, in cents."""
from fines import all_paid, dollars, fine_cents

owed = fine_cents(3)
print("Sam was 3 days late. Fine:", dollars(owed))
print("Sam pays $0.30. All paid?", all_paid(owed, 30))
total = 0
for day in range(10):
    total += fine_cents(1)
print("Ten fines of 10 cents add up to:", dollars(total))
