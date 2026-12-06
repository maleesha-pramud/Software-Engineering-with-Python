"""Lab 1: three surprises from a real LLM. Usage: python break_it.py"""
import llm

print("--- Surprise 1: same question, different answers")
for i in range(3):
    r = llm.chat("In one short sentence, recommend a classic mystery novel.",
                 temperature=1.0)
    print(f"try {i + 1}: {r['text'].strip()}")

print("\n--- Surprise 2: it forgets you between calls")
llm.chat("Hi! My name is Nimal and my favourite genre is horror.")
r = llm.chat("What is my name and favourite genre?", temperature=0)
print(r["text"].strip())

print("\n--- Surprise 3: it answers about OUR library without knowing it")
r = llm.chat("Is 'Dracula' available to borrow at Pagebound library right now, "
             "and how many copies do we have? Answer in two sentences.",
             temperature=0)
print(r["text"].strip())
