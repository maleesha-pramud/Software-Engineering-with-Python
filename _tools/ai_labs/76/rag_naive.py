"""Lab 1, step 1: ask the model about OUR rules, with no sources."""
import llm

for q in ["What is the late fee per day at Pagebound library?",
          "If I find a book I lost and already paid for, do I get my money back?"]:
    r = llm.chat(q + " Answer in one sentence.", temperature=0)
    print(f"Q: {q}\nA: {r['text'].strip()}\n")
