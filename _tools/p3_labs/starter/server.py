import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from store import Store

store = Store()


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/search":
            text = parse_qs(url.query).get("q", [""])[0]
            self.reply(200, store.search(text))
        elif url.path.startswith("/books/"):
            book = store.get_book(int(url.path.split("/")[-1]))
            self.reply(200 if book else 404, book or {"error": "not found"})
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(size) or b"{}")
        if self.path == "/borrow":
            result = store.borrow(data["book_id"], data["member"])
            status = {"ok": 201, "none_left": 409, "no_such_book": 404}[result]
            self.reply(status, {"result": result})
        elif self.path == "/login":
            user = store.login(data.get("name", ""), data.get("password", ""))
            self.reply(200 if user else 401, user or {"error": "wrong name or password"})
        else:
            self.reply(404, {"error": "not found"})

    def log_message(self, *args):
        pass  # Keep the terminal quiet


if __name__ == "__main__":
    store.reset_demo()
    print("Pagebound is running at http://127.0.0.1:8000  (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
