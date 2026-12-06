"""Offline tests for ResilientLLM. Usage: python -m pytest -q test_resilient.py"""
from llm import LLMError
from resilient import FALLBACK, ResilientLLM

MSG = [{"role": "user", "content": "hi"}]


class Script:
    """Raises or returns, one step per call."""
    def __init__(self, *steps):
        self.steps, self.calls = list(steps), 0

    def chat(self, messages, temperature=0, timeout=60):
        step = self.steps[min(self.calls, len(self.steps) - 1)]
        self.calls += 1
        if isinstance(step, Exception):
            raise step
        return {"text": step}


def make(script):
    waits = []
    return ResilientLLM(script.chat, tries=3, seed=0, sleep=waits.append), waits


def test_retries_a_429_then_succeeds():
    llm, waits = make(Script(LLMError("HTTP 429: slow down"), "hello"))
    assert llm.ask(MSG) == "hello"
    assert len(waits) == 1 and 1 <= waits[0] < 2


def test_does_not_retry_a_bad_request():
    script = Script(LLMError("HTTP 400: bad key"))
    llm, waits = make(script)
    assert llm.ask(MSG) == FALLBACK
    assert script.calls == 1 and waits == []


def test_backoff_doubles_then_gives_up():
    script = Script(LLMError("HTTP 503: overloaded"))
    llm, waits = make(script)
    assert llm.ask(MSG) == FALLBACK
    assert script.calls == 3
    assert 1 <= waits[0] < 2 and 2 <= waits[1] < 4


def test_cache_only_for_temperature_zero():
    script = Script("a", "b", "c")
    llm, _ = make(script)
    assert llm.ask(MSG, temperature=0) == llm.ask(MSG, temperature=0) == "a"
    assert llm.ask(MSG, temperature=1) == "b"
    assert llm.ask(MSG, temperature=1) == "c"
