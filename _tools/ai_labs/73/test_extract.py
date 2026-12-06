"""Tests that run offline: the fake LLM plays the model. Usage: python -m pytest -q"""
import pytest
from extract import BadBook, extract, parse_book
from fake_llm import FakeLLM

GOOD = '{"title": "Dracula", "author": "Bram Stoker", "genre": "horror", "pages": 418}'


def test_fenced_json_is_accepted():
    assert parse_book("```json\n" + GOOD + "\n```")["pages"] == 418


def test_chatty_reply_is_accepted():
    assert parse_book("Sure! Here it is:\n" + GOOD)["genre"] == "horror"


@pytest.mark.parametrize("bad", [
    '{"title": "Dracula", "author": "Bram Stoker", "genre": "Gothic", "pages": 418}',
    '{"title": "Dracula", "author": "Bram Stoker", "genre": "horror", "pages": "about 400"}',
    '{"title": "Dracula", "genre": "horror", "pages": 418}',
    "I could not find a book in that text.",
])
def test_bad_replies_are_rejected(bad):
    with pytest.raises(BadBook):
        parse_book(bad)


def test_one_retry_fixes_a_bad_reply():
    fake = FakeLLM(replies=[GOOD.replace("horror", "Gothic"), GOOD])
    assert extract("dracula blurb", chat=fake.chat)["genre"] == "horror"
    assert fake.calls == 2


def test_gives_up_after_two_bad_replies():
    fake = FakeLLM(replies=["no idea"])
    with pytest.raises(BadBook, match="gave up"):
        extract("a recipe", chat=fake.chat)
    assert fake.calls == 2
