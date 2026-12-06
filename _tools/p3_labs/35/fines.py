"""Money in whole cents: integers are exact."""
FINE_PER_DAY_CENTS = 10        # 10 cents a day


def fine_cents(days_late):
    return max(0, days_late) * FINE_PER_DAY_CENTS


def all_paid(owed_cents, paid_cents):
    return owed_cents - paid_cents <= 0


def dollars(cents):
    """Turn cents into text for people: 30 -> '$0.30'."""
    return f"${cents // 100}.{cents % 100:02d}"
