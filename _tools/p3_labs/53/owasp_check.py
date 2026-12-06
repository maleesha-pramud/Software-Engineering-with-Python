"""Lab: test Pagebound's 'My loans' screen like an attacker would. Usage: python owasp_check.py
Start the server first. Only ever run checks like this against your own app.
"""
import json
import sqlite3
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(method, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def log_in(name, password):
    status, reply = call("POST", "/v1/sessions", {"name": name, "password": password})
    return reply.get("token") if status == 201 else None


def show(label, allowed, status, reply):
    items = reply.get("items")
    if items is not None:
        seen = ", ".join(i["title"] for i in items) or "(no loans)"
    else:
        seen = reply["error"]["code"] if isinstance(reply.get("error"), dict) else json.dumps(reply)
    verdict = "LEAK" if items and not allowed else "ok"
    print(f"{label:<32} {status}  {seen:<16} {verdict}")


alex = log_in("alex", "alex2009")
call("POST", "/v1/loans", {"book_id": 2}, token=alex)  # Alex borrows Emma (borrowing needs a login since v1.0)
print("Alex has borrowed 'Emma'. Who can see that?\n")
show("1. Nobody logged in:", False, *call("GET", "/v1/members/alex/loans"))
sam = log_in("sam", "pass123")
show("2. Sam, logged in:" if sam else "2. Sam (no way to log in yet):", False,
     *call("GET", "/v1/members/alex/loans", token=sam))
show("3. Alex, about alex:" if alex else "3. Alex (no way to log in yet):", bool(alex),
     *call("GET", "/v1/members/alex/loans", token=alex))

print("\nSomeone copies pagebound.db (an old backup, a lost laptop). The users table:")
with sqlite3.connect("pagebound.db") as db:
    for _, name, password, _ in db.execute("SELECT * FROM users"):
        readable = "scrypt$" not in password
        print(f"   {name:<6} {password[:40] + ('...' if len(password) > 40 else ''):<44} "
              f"{'READABLE' if readable else 'hashed'}")
