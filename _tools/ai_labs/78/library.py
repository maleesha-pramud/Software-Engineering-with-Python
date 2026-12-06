"""Pagebound's real functions: the 'tools' an agent may call. Plain Python, no AI."""
import csv

BOOKS = {int(b["id"]): b for b in csv.DictReader(open("books.csv"))}
ON_LOAN = {6: 2, 10: 1, 17: 3}            # book id -> copies out right now
RESERVATIONS = []                        # (member_id, book_id)


def search_catalog(query):
    q = query.lower()
    return [{"id": i, "title": b["title"], "author": b["author"]}
            for i, b in BOOKS.items()
            if q in (b["title"] + " " + b["author"] + " " + b["genre"]).lower()][:5]


def check_availability(book_id):
    b = BOOKS[book_id]
    free = int(b["copies"]) - ON_LOAN.get(book_id, 0)
    return {"id": book_id, "title": b["title"], "copies": int(b["copies"]), "available": free}


def reserve(member_id, book_id):
    RESERVATIONS.append((member_id, book_id))
    return {"reserved": BOOKS[book_id]["title"], "for_member": member_id}
