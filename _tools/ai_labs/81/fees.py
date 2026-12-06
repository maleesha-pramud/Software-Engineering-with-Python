"""Lab 2: the late fee is a rule from the handbook, so write it as a rule."""
FEE_PER_DAY = 20      # cents
MAX_FEE = 500         # cents (5 dollars)


def late_fee(days_late, childrens_item=False):
    """Fee in cents for one item. Handbook, 'Late fees' section."""
    if childrens_item or days_late <= 0:
        return 0
    return min(days_late * FEE_PER_DAY, MAX_FEE)
