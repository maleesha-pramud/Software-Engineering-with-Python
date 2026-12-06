"""Lab 1: a simple answerer with no LLM, and its eval score.
It returns the sentence from the best chunk that shares the most words with the question."""
import re
from evals import TEXT, run_answers
from retriever import Retriever, chunk_sections

retriever = Retriever(chunk_sections(TEXT))
STOP = {"the", "a", "i", "my", "do", "you", "can", "how", "is", "what", "of", "for", "to", "get"}

def words(s):
    return set(re.findall(r"[a-z0-9']+", s.lower())) - STOP

def baseline_ask(question):
    chunk, score = retriever.search(question, k=1)[0]
    if score < 0.1:
        return "I don't know. Please ask at the desk."
    sentences = re.split(r"(?<=\.)\s+", chunk.split("\n", 2)[-1])
    return max(sentences, key=lambda s: len(words(s) & words(question)))

run_answers(baseline_ask)
