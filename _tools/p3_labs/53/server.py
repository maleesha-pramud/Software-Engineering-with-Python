import json
import os
import signal
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import audiobooks  # noqa: F401  (registers the audiobook kind)
import stats
from auth import Sessions
from loans import LoanService
from notifiers import EmailNotifier, LogNotifier
from store import Store

store = Store(os.environ.get("DB_PATH", "pagebound.db"))  # Tests use their own database
# The environment picks the notifier: a real mail server in production, a log file on your laptop.
notifier = EmailNotifier(os.environ["MAIL_HOST"]) if "MAIL_HOST" in os.environ else LogNotifier()
loan_service = LoanService(store, notifier)
sessions = Sessions()


# Each route is a small function: (query, body) -> (status, reply). Easy to read, easy to add.
STATUS = {"ok": 201, "returned": 200, "none_left": 409, "no_such_book": 404, "no_such_loan": 404,
          "not_for_loan": 409}


def health(query, body):
    return 200, {"status": "ok"}


def show_stats(query, body):
    return 200, stats.top_pages()


def search(query, body):
    return 200, store.search(query.get("q", ""))


def show_book(book_id):
    book = store.get_book(book_id)
    return (200, book) if book else (404, {"error": "not found"})


def borrow(query, body):
    result = loan_service.borrow(body["book_id"], body["member"])
    return STATUS[result["result"]], result


def return_book(query, body):
    result = store.return_book(body["loan_id"])
    return STATUS[result["result"]], result


def login(query, body):
    user = store.login(body.get("name", ""), body.get("password", ""))
    return (200, user) if user else (401, {"error": "wrong name or password"})


# ---------- Version 1 of the API: one error shape, objects not lists, pages ----------
MESSAGES = {"none_left": "No copies are free right now.", "no_such_book": "There is no such book.",
            "no_such_loan": "There is no open loan with that id.",
            "not_for_loan": "This item can't be borrowed."}


def error(status, code, message):
    return status, {"error": {"code": code, "message": message}}


def require(body, *fields):
    """Check the request has every field. Returns an error reply, or None."""
    for field in fields:
        if field not in body:
            return error(400, "missing_field", f"'{field}' is required")
    return None


def v1_books(query, body):
    try:
        limit = min(int(query.get("limit", 20)), 100)  # never more than 100 per page
        offset = max(int(query.get("offset", 0)), 0)
    except ValueError:
        return error(400, "bad_number", "limit and offset must be whole numbers")
    text = query.get("q", "")
    items, total = store.find_books(text, limit, offset)
    more = offset + limit < total
    next_page = f"/v1/books?{urlencode({'q': text, 'limit': limit, 'offset': offset + limit})}" if more else None
    return 200, {"items": items, "total": total, "next": next_page}


def v1_book(book_id):
    book = store.get_book(book_id)
    return (200, book) if book else error(404, "no_such_book", MESSAGES["no_such_book"])


def v1_borrow(query, body, auth_header):
    """Borrow as yourself. Who you are comes from the token, never from the body."""
    user = sessions.current_user(auth_header)
    if user is None:
        return error(401, "not_logged_in", "Log in first.")
    problem = require(body, "book_id")
    if problem:
        return problem
    member = body.get("member", user["name"]) if user["is_admin"] else user["name"]
    result = loan_service.borrow(body["book_id"], member)
    if result["result"] != "ok":
        return error(STATUS[result["result"]], result["result"], MESSAGES[result["result"]])
    return 201, {"loan_id": result["loan_id"], "due_on": result["due_on"], "member": member}


def v1_return(query, body):
    problem = require(body, "loan_id")
    if problem:
        return problem
    result = store.return_book(body["loan_id"])
    if result["result"] != "returned":
        return error(404, result["result"], MESSAGES[result["result"]])
    return 200, {"returned": True}


def v1_login(query, body):
    problem = require(body, "name", "password")
    if problem:
        return problem
    user = store.login(body["name"], body["password"])
    if not user:
        return error(401, "wrong_login", "Wrong name or password.")
    return 201, {"token": sessions.start(user), "user": user}


def v1_logout(auth_header):
    if not sessions.end(auth_header):
        return error(401, "not_logged_in", "Log in first.")
    return 200, {"logged_out": True}


def v1_member_loans(member, auth_header):
    """A member's open loans: only for that member, or an admin."""
    user = sessions.current_user(auth_header)
    if user is None:
        return error(401, "not_logged_in", "Log in first.")  # Who are you?
    if user["name"] != member and not user["is_admin"]:
        return error(403, "not_yours", "You can only see your own loans.")  # Are you allowed?
    return 200, {"items": store.member_loans(member)}


ROUTES = {
    ("GET", "/health"): health,
    ("GET", "/stats"): show_stats,
    ("GET", "/search"): search,
    ("POST", "/borrow"): borrow,
    ("POST", "/return"): return_book,
    ("POST", "/login"): login,
    ("GET", "/v1/books"): v1_books,
    ("POST", "/v1/returns"): v1_return,
    ("POST", "/v1/sessions"): v1_login,
}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def do_DELETE(self):
        self.route("DELETE")

    def route(self, method):
        url = urlparse(self.path)
        query = {key: values[0] for key, values in parse_qs(url.query).items()}
        body = {}
        if method == "POST":
            size = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(size) or b"{}")
        else:
            stats.record(url.path, self.headers)
        if method == "GET" and url.path.startswith("/books/"):
            status, reply = show_book(int(url.path.split("/")[-1]))
        elif method == "GET" and url.path.startswith("/v1/books/"):
            status, reply = v1_book(int(url.path.split("/")[-1]))
        elif method == "GET" and url.path.startswith("/v1/members/") and url.path.endswith("/loans"):
            status, reply = v1_member_loans(url.path.split("/")[3], self.headers.get("Authorization"))
        elif method == "POST" and url.path == "/v1/loans":
            status, reply = v1_borrow(query, body, self.headers.get("Authorization"))
        elif method == "DELETE" and url.path == "/v1/sessions":
            status, reply = v1_logout(self.headers.get("Authorization"))
        elif (method, url.path) in ROUTES:
            status, reply = ROUTES[(method, url.path)](query, body)
        else:
            status, reply = 404, {"error": "not found"}
        self.reply(status, reply)

    def log_message(self, *args):
        pass  # Keep the terminal quiet


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # Windows: never share a port with another copy


def stop(signum, frame):
    raise KeyboardInterrupt  # "docker stop" sends SIGTERM: treat it like Ctrl+C


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))  # The environment decides, not the code
    host = os.environ.get("HOST", "127.0.0.1")  # In a container: 0.0.0.0
    signal.signal(signal.SIGTERM, stop)
    store.reset_demo()
    try:
        server = Server((host, port), Handler)
    except OSError as error:
        sys.exit(f"Port {port} is busy. Is another Pagebound still running? ({error})")
    print(f"Pagebound is running at http://{host}:{port}  (process {os.getpid()}, Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()  # Give the port back to the operating system
        print("Pagebound stopped cleanly.")
