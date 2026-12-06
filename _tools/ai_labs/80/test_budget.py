"""A cost and speed gate for CI, like the quality gate in note 77."""
import io, json
import app
from day import run_day
from sim_model import SimModel
from trace_day import V35
from tracing import traced


def simulate(settings):
    log = io.StringIO()
    run_day(settings, traced(SimModel().chat, log))
    return [json.loads(line) for line in log.getvalue().splitlines()]


def test_month_stays_under_budget():
    assert sum(r["cost"] for r in simulate(V35)) * 30 < 150


def test_librarian_p95_under_5_seconds():
    ms = sorted(r["ms"] for r in simulate(V35) if r["feature"] == "librarian")
    assert ms[int(len(ms) * 0.95)] < 5000


def test_summary_is_cached_until_a_new_review():
    calls = []
    fake = lambda messages, **kw: calls.append(1) or {"text": "ok"}
    reviews = ["Great.", "Slow."]
    app.SUMMARY_CACHE.clear()
    app.summarize(6, reviews, fake, V35)
    app.summarize(6, reviews, fake, V35)
    reviews.append("Loved it.")
    app.summarize(6, reviews, fake, V35)
    assert len(calls) == 2
