import json
import threading
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
MEMBERS = 20

start_together = threading.Barrier(MEMBERS)
statuses = []


def borrow(member):
    body = json.dumps({"book_id": 1, "member": member}).encode()
    request = urllib.request.Request(
        BASE + "/borrow", data=body, method="POST", headers={"Content-Type": "application/json"}
    )
    start_together.wait()  # Everyone presses "Borrow" at the same moment
    try:
        with urllib.request.urlopen(request) as response:
            statuses.append(response.status)
    except urllib.error.HTTPError as error:
        statuses.append(error.code)


threads = [threading.Thread(target=borrow, args=(f"member{i}",)) for i in range(MEMBERS)]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()

with urllib.request.urlopen(BASE + "/books/1") as response:
    book = json.loads(response.read())

print(f"{MEMBERS} members pressed Borrow on '{book['title']}', which has {book['copies']} copies.")
print(f"Loans handed out: {book['loans']}   Copies left on the shelf: {book['available']}")
print("BOSS CHECK:", "PASS" if book["loans"] == book["copies"] and book["available"] == 0 else "FAIL")
