"""Lab: does 'Log out' really log you out? Start the server first. Usage: python logout_check.py"""
import json
import re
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
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


status, body = call("POST", "/v1/sessions", {"name": "sam", "password": "pass123"})
token = json.loads(body)["token"]
print("1. Sam logs in:            ", status)
print("2. Sam opens 'My loans':   ", call("GET", "/v1/members/sam/loans", token=token)[0])
status, body = call("DELETE", "/v1/sessions", token=token)
message = re.search(r"Message: (.*?)\.<", body)  # http.server's own HTML error page
print("3. Sam presses 'Log out':  ", status, message.group(1) if message else body)
print("4. The old token, again:   ", call("GET", "/v1/members/sam/loans", token=token)[0],
      "(should be 401)")
