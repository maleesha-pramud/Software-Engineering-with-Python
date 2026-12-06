"""Offline tests for the agent's guardrails. Usage: python -m pytest -q test_agent.py"""
import library
from agent import MAX_STEPS, check_call, run_agent
from fake_llm import FakeLLM

NO = lambda prompt: "n"
YES = lambda prompt: "y"


def test_unknown_tool_is_refused():
    assert "unknown tool" in check_call({"tool": "delete_member", "args": {"id": 1}})


def test_wrong_argument_type_is_refused():
    assert "must be int" in check_call({"tool": "check_availability",
                                        "args": {"book_id": "6"}})


def test_model_cannot_choose_the_member():
    assert "needs args" in check_call({"tool": "reserve",
                                       "args": {"member_id": 42, "book_id": 6}})


def test_step_limit_stops_a_loop():
    fake = FakeLLM(replies=['{"tool": "search_catalog", "args": {"query": "x"}}'])
    assert run_agent("loop", 7, chat=fake.chat).startswith("Sorry")
    assert fake.calls == MAX_STEPS


def test_reserve_needs_a_yes_and_uses_the_session_member():
    library.RESERVATIONS.clear()
    script = ['{"tool": "reserve", "args": {"book_id": 6}}', '{"answer": "ok"}']
    run_agent("reserve dracula", 7, chat=FakeLLM(replies=script).chat, confirm=NO)
    assert library.RESERVATIONS == []
    run_agent("reserve dracula", 7, chat=FakeLLM(replies=script).chat, confirm=YES)
    assert library.RESERVATIONS == [(7, 6)]
