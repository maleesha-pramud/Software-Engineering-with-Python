"""Lab 1 step 1, and Lab 2: search by meaning with an AI embedding model.
Embeddings are saved to book_vectors.json, so we pay for each book only once."""
import csv, json, os
import numpy as np
import llm

books = list(csv.DictReader(open("books.csv")))
CACHE = "book_vectors.json"

if os.path.exists(CACHE):
    vecs = np.array(json.load(open(CACHE)))
else:
    texts = [f"{b['title']}. {b['genre']}. {b['description']}" for b in books]
    vecs = np.array(llm.embed(texts))                 # one API call for all 30
    json.dump(vecs.tolist(), open(CACHE, "w"))
vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
print(f"{len(vecs)} books, {vecs.shape[1]} numbers each\n")

def search(query, n=3):
    q = np.array(llm.embed([query])[0])
    q /= np.linalg.norm(q)
    scores = vecs @ q
    best = np.argsort(-scores)[:n]
    print(f"{query!r}: " + ", ".join(f"{books[i]['title']} ({scores[i]:.2f})" for i in best))

for query in ["scary monster", "spooky", "a sad story about a dog",
              "adventure on the ocean", "how to live a calm life"]:
    search(query)
