import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import stats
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
        stats.record(url.path, self.headers)
        if url.path == "/search":
            text = parse_qs(url.query).get("q", [""])[0]
            self.reply(200, store.search(text))
        elif url.path == "/stats":
            self.reply(200, stats.top_pages())
        elif url.path == "/health":
            self.reply(200, {"status": "ok"})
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
            status = {"ok": 201, "none_left": 409, "no_such_book": 404}[result["result"]]
            self.reply(status, result)
        elif self.path == "/return":
            result = store.return_book(data["loan_id"])
            self.reply(200 if result["result"] == "returned" else 404, result)
        elif self.path == "/login":
            user = store.login(data.get("name", ""), data.get("password", ""))
            self.reply(200 if user else 401, user or {"error": "wrong name or password"})
        else:
            self.reply(404, {"error": "not found"})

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
