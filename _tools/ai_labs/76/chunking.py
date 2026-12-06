"""Lab 1, step 2: does the best chunk contain the answer? Two ways to cut."""
from retriever import Retriever, chunk_fixed, chunk_sections

text = open("policies.md").read()
print(f"Handbook: {len(text.split())} words, about {round(len(text.split()) * 1.3)} tokens\n")

for name, chunks in [("fixed 200 characters", chunk_fixed(text)),
                     ("one chunk per section", chunk_sections(text))]:
    r = Retriever(chunks)
    print(f"--- {name}: {len(chunks)} chunks")
    for question in ["How much is the late fee per day?",
                     "Can I get my money back if I find a lost book?"]:
        best, score = r.search(question, k=1)[0]
        print(f"Q: {question}\n   best chunk ({score:.2f}): {best[:150]!r}")
    print()
