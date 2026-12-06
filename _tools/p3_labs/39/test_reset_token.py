from datetime import datetime, timedelta

from reset_token import check_token, new_token, use_token

NOW = datetime(2026, 11, 24, 10, 0)


def test_fresh_token_works():
    token, record = new_token(NOW)
    assert check_token(token, record, NOW + timedelta(minutes=5))


def test_token_expires_after_one_hour():
    token, record = new_token(NOW)
    assert not check_token(token, record, NOW + timedelta(hours=1, minutes=1))


def test_token_cannot_be_used_twice():
    token, record = new_token(NOW)
    use_token(record)
    assert not check_token(token, record, NOW)


def test_wrong_token_is_rejected():
    _, record = new_token(NOW)
    assert not check_token("not-the-real-token", record, NOW)
