"""Lab 1: try the pull request the way a reviewer should: run it, and poke at the edges."""
import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())
    except (ConnectionError, urllib.error.URLError) as error:
        return "no reply", f"the server crashed on this request ({type(error).__name__})"


status, loan = call("POST", "/borrow", {"book_id": 1, "member": "sam"})
print("1. Sam borrows Dune:          ", status, loan)
print("2. Sam returns it:            ", *call("POST", "/return", {"loan_id": loan["loan_id"]}))
print("3. Sam returns it AGAIN:      ", *call("POST", "/return", {"loan_id": loan["loan_id"]}))
print("4. Dune now:                  ", *call("GET", "/books/1"))
print("5. Return a loan that is not: ", *call("POST", "/return", {"loan_id": 999}))
