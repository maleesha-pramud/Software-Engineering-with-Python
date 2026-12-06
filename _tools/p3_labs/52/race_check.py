"""20 members press Borrow on Dune at once. Usage: python race_check.py [port ...]
With two ports, the members are shared between two servers, like behind a load balancer."""
import json
import sys
import threading
import urllib.error
import urllib.request

PORTS = sys.argv[1:] or ["8000"]
BASE = f"http://127.0.0.1:{PORTS[0]}"
MEMBERS = 20

start_together = threading.Barrier(MEMBERS)
statuses = []


def borrow(member, port):
    body = json.dumps({"book_id": 1, "member": member}).encode()
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/borrow", data=body, method="POST", headers={"Content-Type": "application/json"}
    )
    start_together.wait()  # Everyone presses "Borrow" at the same moment
    try:
        with urllib.request.urlopen(request) as response:
            statuses.append(response.status)
    except urllib.error.HTTPError as error:
        statuses.append(error.code)


threads = [threading.Thread(target=borrow, args=(f"member{i}", PORTS[i % len(PORTS)]))
           for i in range(MEMBERS)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()

with urllib.request.urlopen(BASE + "/books/1") as response:
    book = json.loads(response.read())

servers = f" through {len(PORTS)} servers" if len(PORTS) > 1 else ""
print(f"{MEMBERS} members pressed Borrow on '{book['title']}'{servers}, which has {book['copies']} copies.")
print(f"Loans handed out: {book['loans']}   Copies left on the shelf: {book['available']}")
print("BOSS CHECK:", "PASS" if book["loans"] == book["copies"] and book["available"] == 0 else "FAIL")
