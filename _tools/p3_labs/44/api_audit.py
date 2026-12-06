"""Lab: look at Pagebound's API the way the mobile team does. Usage: python api_audit.py [v1]"""
import json
import sqlite3
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
V1 = "v1" in sys.argv


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request) as response:
            raw = response.read()
            return response.status, json.loads(raw), len(raw)
    except urllib.error.HTTPError as error:
        raw = error.read()
        return error.code, json.loads(raw), len(raw)
    except (ConnectionError, urllib.error.URLError):
        return "no reply", "the server crashed", 0


# The library imports its catalogue: 5,000 more books
with sqlite3.connect("pagebound.db") as db:
    db.executemany("INSERT INTO books (title, copies, available) VALUES (?, 1, 1)",
                   [(f"Book {n:04d}",) for n in range(1, 5001)])

if V1:
    status, body, size = call("GET", "/v1/books?q=Book&limit=20")
    print(f"1. Search 'Book':      {status}, {len(body['items'])} of {body['total']} items, "
          f"{size:,} bytes, next: {body['next']}")
    print(f"2. One result:         {body['items'][0]}")
    print(f"3. Unknown book:       {call('GET', '/v1/books/99999')[:2]}")
    print(f"4. Borrow a magazine:  {call('POST', '/v1/loans', {'book_id': 4, 'member': 'sam'})[:2]}")
    print(f"5. Forgot the member:  {call('POST', '/v1/loans', {'book_id': 1})[:2]}")
else:
    status, body, size = call("GET", "/search?q=Book")
    print(f"1. Search 'Book':      {status}, {len(body)} items, {size:,} bytes")
    print(f"2. One result:         {body[0]}")
    print(f"3. Unknown book:       {call('GET', '/books/99999')[:2]}")
    print(f"4. Borrow a magazine:  {call('POST', '/borrow', {'book_id': 4, 'member': 'sam'})[:2]}")
    print(f"5. Forgot the member:  {call('POST', '/borrow', {'book_id': 1})[:2]}")
    print(f"6. Wrong password:     {call('POST', '/login', {'name': 'sam', 'password': 'x'})[:2]}")
