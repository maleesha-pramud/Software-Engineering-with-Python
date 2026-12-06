"""Lab 2: let the computer make the vectors (TF-IDF), then find books like this."""
import csv
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

books = list(csv.DictReader(open("books.csv")))
texts = [f"{b['genre']} {b['genre']} {b['description']}" for b in books]

vectorizer = TfidfVectorizer(stop_words="english")
vectors = vectorizer.fit_transform(texts)          # one row of numbers per book
print(f"Each book is now a vector of {vectors.shape[1]} numbers\n")

def like(title, n=3):
    i = next(k for k, b in enumerate(books) if b["title"] == title)
    scores = cosine_similarity(vectors[i], vectors)[0]
    best = sorted(range(len(books)), key=lambda k: -scores[k])
    picks = [f"{books[k]['title']} ({scores[k]:.2f})" for k in best if k != i][:n]
    print(f"Like {title}: " + ", ".join(picks))

def search(query, n=3):
    scores = cosine_similarity(vectorizer.transform([query]), vectors)[0]
    best = sorted(range(len(books)), key=lambda k: -scores[k])[:n]
    found = [f"{books[k]['title']} ({scores[k]:.2f})" for k in best if scores[k] > 0]
    print(f"Search {query!r}: {found if found else 'nothing found'}")

like("Dracula")
like("Treasure Island")
like("The Time Machine")
print()
search("scary monster")
search("adventure on the ocean")
search("spooky")
