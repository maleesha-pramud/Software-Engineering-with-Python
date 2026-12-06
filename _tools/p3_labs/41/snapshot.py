"""A safety net for refactoring: record what the API answers now, then compare later.

First run: saves snapshot.json. Later runs: compares every answer with the saved one.
Start the server fresh before each run, so the data is the same.
"""
import json
import os
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
REQUESTS = [
    ("GET", "/health", None), ("GET", "/books/1", None), ("GET", "/books/99", None),
    ("GET", "/search?q=Du", None), ("POST", "/borrow", {"book_id": 1, "member": "sam"}),
    ("POST", "/return", {"loan_id": 1}), ("POST", "/return", {"loan_id": 1}),
    ("POST", "/return", {"loan_id": 999}), ("POST", "/login", {"name": "sam", "password": "pass123"}),
    ("POST", "/login", {"name": "sam", "password": "wrong"}), ("GET", "/nowhere", None),
]


def call(method, path, body):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request) as response:
            return [response.status, json.loads(response.read())]
    except urllib.error.HTTPError as error:
        return [error.code, json.loads(error.read())]


answers = [call(*r) for r in REQUESTS]
if not os.path.exists("snapshot.json"):
    json.dump(answers, open("snapshot.json", "w"), indent=1)
    print(f"Saved {len(answers)} answers to snapshot.json")
else:
    saved = json.load(open("snapshot.json"))
    same = 0
    for (method, path, _), old, new in zip(REQUESTS, saved, answers):
        if old == new:
            same += 1
        else:
            print(f"DIFFERENT  {method} {path}\n   before: {old}\n   now:    {new}")
    print(f"{same} of {len(answers)} answers are the same")
