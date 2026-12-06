"""Lab 1, step 2: four kinds of reply that models often give, fed to json.loads.
(Written by hand to show each kind. Runs offline.)"""
import json

replies = {
    "clean": '{"title": "Dracula", "author": "Bram Stoker", "genre": "horror", "pages": 418}',
    "chatty": 'Sure! Here is the book as JSON:\n{"title": "Dracula", "author": "Bram Stoker", '
              '"genre": "horror", "pages": 418}',
    "fenced": '```json\n{"title": "Dracula", "author": "Bram Stoker", "genre": "horror", '
              '"pages": 418}\n```',
    "wrong values": '{"title": "Dracula", "author": "Bram Stoker", "genre": "Gothic", '
                    '"pages": "about 400"}',
}

for name, text in replies.items():
    try:
        book = json.loads(text)
        print(f"{name:<13} parsed: genre={book['genre']!r}, pages={book['pages']!r}")
    except json.JSONDecodeError as e:
        print(f"{name:<13} CRASH: {e}")
