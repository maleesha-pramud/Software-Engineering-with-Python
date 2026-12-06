import sqlite3

import pytest

from auth import Sessions, check_password, hash_password
from store import Store


@pytest.fixture
def store(tmp_path):
    store = Store(str(tmp_path / "test.db"))
    store.reset_demo()
    return store


def test_the_database_never_holds_a_readable_password(store):
    with sqlite3.connect(store.path) as db:
        stored = [row[0] for row in db.execute("SELECT password_hash FROM users")]
    assert "pass123" not in " ".join(stored)
    assert all(value.startswith("scrypt$") for value in stored)


def test_same_password_gives_a_different_hash_each_time():
    assert hash_password("pass123") != hash_password("pass123")  # thanks to the salt


def test_check_password():
    stored = hash_password("pass123")
    assert check_password("pass123", stored)
    assert not check_password("pass124", stored)


def test_login_still_works_and_refuses_a_wrong_password(store):
    assert store.login("sam", "pass123") == {"id": 2, "name": "sam", "is_admin": False}
    assert store.login("sam", "wrong") is None
    assert store.login("nobody", "pass123") is None


def test_a_token_means_a_user_and_a_made_up_one_means_nobody():
    sessions = Sessions()
    token = sessions.start({"name": "sam"})
    assert sessions.current_user(f"Bearer {token}") == {"name": "sam"}
    assert sessions.current_user("Bearer made-up") is None
    assert sessions.current_user(None) is None


def test_logging_out_ends_the_session():
    sessions = Sessions()
    token = sessions.start({"name": "sam"})
    assert sessions.end(f"Bearer {token}")
    assert sessions.current_user(f"Bearer {token}") is None
