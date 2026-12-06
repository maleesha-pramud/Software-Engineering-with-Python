"""Integration tests: start the REAL server, on a spare port, with its own empty database,
and talk to it over HTTP, exactly like the phone app does."""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

import pytest


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))  # Port 0: "operating system, pick any free port"
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def api(tmp_path_factory):
    port = free_port()
    env = {**os.environ, "PORT": str(port), "DB_PATH": str(tmp_path_factory.mktemp("db") / "test.db")}
    server = subprocess.Popen([sys.executable, "server.py"], env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    for _ in range(50):  # Wait until it answers (at most 5 seconds)
        try:
            urllib.request.urlopen(base + "/health")
            break
        except OSError:
            time.sleep(0.1)
    yield base
    server.terminate()
    server.wait()


def call(base, method, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(base + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        text = error.read()
        return error.code, json.loads(text) if text.startswith(b"{") else text.decode()[:60]


def log_in(api, name, password):
    status, reply = call(api, "POST", "/v1/sessions", {"name": name, "password": password})
    assert status == 201
    return reply["token"]


def test_health(api):
    assert call(api, "GET", "/health") == (200, {"status": "ok"})


def test_a_member_sees_their_own_loans(api):
    alex = log_in(api, "alex", "alex2009")
    call(api, "POST", "/v1/loans", {"book_id": 2}, token=alex)
    status, reply = call(api, "GET", "/v1/members/alex/loans", token=alex)
    assert status == 200
    assert [loan["title"] for loan in reply["items"]] == ["Emma"]


def test_nobody_sees_someone_elses_loans(api):
    sam = log_in(api, "sam", "pass123")
    assert call(api, "GET", "/v1/members/alex/loans", token=sam)[0] == 403
    assert call(api, "GET", "/v1/members/alex/loans")[0] == 401


def test_log_out_really_logs_you_out(api):
    sam = log_in(api, "sam", "pass123")
    assert call(api, "DELETE", "/v1/sessions", token=sam)[0] == 200
    assert call(api, "GET", "/v1/members/sam/loans", token=sam)[0] == 401


def test_borrowing_needs_a_login(api):
    assert call(api, "POST", "/v1/loans", {"book_id": 1, "member": "sam"})[0] == 401


def test_nobody_can_borrow_as_someone_else(api):
    sam = log_in(api, "sam", "pass123")
    status, reply = call(api, "POST", "/v1/loans", {"book_id": 1, "member": "alex"}, token=sam)
    assert (status, reply["member"]) == (201, "sam")  # the loan is Sam's, whatever the body says
