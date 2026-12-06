"""Page statistics, added by a teammate: 'which pages are popular?'"""
import time

REQUESTS = []  # Every request, forever


def record(path, headers):
    REQUESTS.append({"path": path, "headers": dict(headers), "at": time.time()})


def top_pages(n=5):
    counts = {}
    for request in REQUESTS:
        counts[request["path"]] = counts.get(request["path"], 0) + 1
    return sorted(counts.items(), key=lambda item: -item[1])[:n]
