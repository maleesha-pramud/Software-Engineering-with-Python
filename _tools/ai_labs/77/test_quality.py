"""A quality gate for CI: fail the build if retrieval gets worse.
Usage: python -m pytest -q test_quality.py"""
from evals import TEXT, retrieval_hit_rate
from retriever import chunk_fixed, chunk_sections

MIN_HIT_RATE_TOP3 = 0.95


def test_section_chunking_meets_the_bar():
    assert retrieval_hit_rate(chunk_sections(TEXT), k=3) >= MIN_HIT_RATE_TOP3


def test_the_gate_would_catch_a_bad_change():
    # If someone switched to 200-character chunks, this is what CI would see.
    assert retrieval_hit_rate(chunk_fixed(TEXT, 200), k=3) < MIN_HIT_RATE_TOP3
