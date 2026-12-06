"""Every line of the handbook rule, as a test. A rule can be checked; a model can only be scored."""
from fees import late_fee


def test_on_time_is_free():
    assert late_fee(0) == 0


def test_twenty_cents_a_day():
    assert late_fee(1) == 20 and late_fee(9) == 180


def test_never_more_than_five_dollars():
    assert late_fee(25) == 500 and late_fee(400) == 500


def test_childrens_items_are_free():
    assert late_fee(30, childrens_item=True) == 0
