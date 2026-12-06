"""Score a question-answering system against the golden set.
Two kinds of eval: did we FIND the right section? Is the ANSWER right?"""
import json, re
from retriever import Retriever

GOLDEN = json.load(open("golden.json"))
TEXT = open("policies.md").read()


FLAT = re.sub(r"\s+", " ", TEXT)


def section_span(name):
    start = FLAT.find("## " + name)
    end = FLAT.find("## ", start + 3)
    return start, (end if end != -1 else len(FLAT))


def is_hit(chunk, golden):
    """A hit: the chunk comes from the right section AND holds the key fact."""
    flat = re.sub(r"\s+", " ", chunk).strip()
    pos = FLAT.find(flat)
    start, end = section_span(golden["section"])
    overlaps = pos < end and pos + len(flat) > start
    return overlaps and any(opt.lower() in flat.lower() for opt in golden["must"][0])


def retrieval_hit_rate(chunks, k):
    """Share of in-scope questions where one of the top k chunks is a hit."""
    r = Retriever(chunks)
    cases = [g for g in GOLDEN if g["section"]]
    hits = sum(any(is_hit(text, g) for text, _ in r.search(g["q"], k)) for g in cases)
    return hits / len(cases)


def answer_ok(answer, golden):
    """Every group in 'must' needs at least one of its options in the answer."""
    a = answer.lower()
    return all(any(opt.lower() in a for opt in group) for group in golden["must"])


def run_answers(ask):
    results = [(g, ask(g["q"])) for g in GOLDEN]
    for g, a in results:
        mark = "PASS" if answer_ok(a, g) else "FAIL"
        print(f"{mark}  {g['q'][:52]:<52} -> {a[:70]}")
    score = sum(answer_ok(a, g) for g, a in results) / len(results)
    print(f"\nAnswer score: {score:.0%} ({sum(answer_ok(a, g) for g, a in results)}"
          f" of {len(results)})")
    return score
