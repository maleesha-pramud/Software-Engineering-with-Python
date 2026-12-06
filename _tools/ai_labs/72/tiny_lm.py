"""A toy language model: it only knows which word tends to follow which.
Usage: python tiny_lm.py [temperature]      (no API key needed)"""
import csv, random, sys
from collections import Counter, defaultdict

temperature = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0

# 1. "Training": read every book description and count word pairs.
follows = defaultdict(Counter)
for book in csv.DictReader(open("books.csv")):
    words = ["<start>"] + book["description"].lower().rstrip(".").split() + ["<end>"]
    for a, b in zip(words, words[1:]):
        follows[a][b] += 1

print("After 'a', the model has seen:", follows["a"].most_common(5))

# 2. "Generating": pick the next word again and again.
def next_word(word):
    options = follows[word]
    if temperature == 0:                       # always the top choice
        return options.most_common(1)[0][0]
    weights = [n ** (1 / temperature) for n in options.values()]
    return random.choices(list(options), weights)[0]

for attempt in range(3):
    word, out = "<start>", []
    while len(out) < 15:
        word = next_word(word)
        if word == "<end>":
            break
        out.append(word)
    print(f"temperature {temperature}, try {attempt + 1}:", " ".join(out))
