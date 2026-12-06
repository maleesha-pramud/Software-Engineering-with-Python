"""Offline tests for the RAG plumbing. Usage: python -m pytest -q test_rag.py"""
from fake_llm import FakeLLM
from rag import ask, bad_citations, build_messages


def test_right_section_is_retrieved_first():
    _, found = build_messages("How much is the late fee per day?")
    assert found[0][0].startswith("## Late fees")


def test_prompt_contains_numbered_sources():
    messages, _ = build_messages("When are you open on Saturday?")
    assert "[1] ## Opening hours" in messages[0]["content"]


def test_citation_to_missing_source_is_caught():
    assert bad_citations("Fees are 20 cents [1], max 5 dollars [7].", 3) == [7]


def test_invented_citation_becomes_dont_know():
    fake = FakeLLM(replies=["Coffee costs 2 dollars [9]."])
    assert ask("Do you sell coffee?", chat=fake.chat).startswith("I don't know")


def test_good_answer_passes_through():
    fake = FakeLLM(replies=["Late fees are 20 cents per day [1]."])
    assert ask("late fee?", chat=fake.chat) == "Late fees are 20 cents per day [1]."
