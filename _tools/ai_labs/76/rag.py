"""Lab 2: Ask the Librarian with RAG: Retrieve, Augment the prompt, Generate.
Usage: python rag.py          (real model)
       python rag.py --show   (offline: print the prompt that would be sent)"""
import re, sys
import llm
from retriever import Retriever, chunk_sections

SYSTEM = """You are the librarian of Pagebound. Answer the member's question using ONLY
the numbered sources below. After each fact, cite its source like [1].
If the sources don't contain the answer, reply exactly:
"I don't know. Please ask at the desk."
Keep answers to two sentences."""

retriever = Retriever(chunk_sections(open("policies.md").read()))


def build_messages(question, k=3):
    found = retriever.search(question, k)
    sources = "\n\n".join(f"[{i}] {text}" for i, (text, _) in enumerate(found, 1))
    return [{"role": "system", "content": SYSTEM + "\n\nSources:\n" + sources},
            {"role": "user", "content": question}], found


def bad_citations(answer, n_sources):
    """Citations that point at a source we never gave: a sign of invention."""
    return [int(c) for c in re.findall(r"\[(\d+)\]", answer)
            if not 1 <= int(c) <= n_sources]


def ask(question, chat=llm.chat):
    messages, found = build_messages(question)
    text = chat(messages, temperature=0)["text"].strip()
    if bad_citations(text, len(found)):
        return "I don't know. Please ask at the desk."
    return text


QUESTIONS = ["How much is the late fee per day?",
             "If I find a book I lost, do I get my money back?",
             "Can my 10-year-old get her own card?",
             "Do you sell coffee?"]

if __name__ == "__main__":
    if "--show" in sys.argv:
        messages, _ = build_messages(QUESTIONS[0])
        for m in messages:
            print(f"--- {m['role']} ---\n{m['content']}\n")
    else:
        for q in QUESTIONS:
            print(f"Q: {q}\nA: {ask(q)}\n")
