from fines import all_paid, dollars, fine_cents


def test_three_days_late_is_thirty_cents():
    assert fine_cents(3) == 30


def test_paying_the_exact_fine_clears_it():
    assert all_paid(fine_cents(3), 30)


def test_ten_fines_add_up_exactly():
    assert sum([fine_cents(1)] * 10) == 100


def test_on_time_costs_nothing():
    assert fine_cents(0) == 0 and fine_cents(-2) == 0


def test_dollars_for_people():
    assert dollars(30) == "$0.30" and dollars(1205) == "$12.05"
