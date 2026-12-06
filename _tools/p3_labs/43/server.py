import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import audiobooks  # noqa: F401  (registers the audiobook kind)
import stats
from loans import LoanService
from notifiers import EmailNotifier, LogNotifier
from store import Store

store = Store()
# The environment picks the notifier: a real mail server in production, a log file on your laptop.
notifier = EmailNotifier(os.environ["MAIL_HOST"]) if "MAIL_HOST" in os.environ else LogNotifier()
loan_service = LoanService(store, notifier)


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


ROUTES = {
    ("GET", "/health"): health,
    ("GET", "/stats"): show_stats,
    ("GET", "/search"): search,
    ("POST", "/borrow"): borrow,
    ("POST", "/return"): return_book,
    ("POST", "/login"): login,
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
        elif (method, url.path) in ROUTES:
            status, reply = ROUTES[(method, url.path)](query, body)
        else:
            status, reply = 404, {"error": "not found"}
        self.reply(status, reply)

    def log_message(self, *args):
        pass  # Keep the terminal quiet


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # Windows: never share a port with another copy


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))  # The environment decides, not the code
    store.reset_demo()
    try:
        server = Server(("127.0.0.1", port), Handler)
    except OSError as error:
        sys.exit(f"Port {port} is busy. Is another Pagebound still running? ({error})")
    print(f"Pagebound is running at http://127.0.0.1:{port}  (process {os.getpid()}, Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()  # Give the port back to the operating system
        print("Pagebound stopped cleanly.")
