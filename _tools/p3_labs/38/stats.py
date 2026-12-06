"""Page statistics that stay small: keep counts, and only the latest requests."""
import time
from collections import Counter, deque

COUNTS = Counter()            # one number per page, not one entry per request
RECENT = deque(maxlen=1000)   # the newest 1,000 requests; older ones fall off


def record(path, headers):
    COUNTS[path] += 1
    RECENT.append({"path": path, "agent": headers.get("User-Agent", ""), "at": time.time()})


def top_pages(n=5):
    return COUNTS.most_common(n)
