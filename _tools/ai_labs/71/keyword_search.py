"""Lab 1: today's search matches exact words only."""
import csv

books = list(csv.DictReader(open("books.csv")))

def search(query):
    words = query.lower().split()
    hits = [b["title"] for b in books
            if any(w in (b["title"] + " " + b["description"]).lower().split() for w in words)]
    print(f"{query!r}: {hits if hits else 'nothing found'}")

search("vampire")
search("scary monster")
search("spooky")
search("adventure on the ocean")
