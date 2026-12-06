"""Lab 1: play 100,000 requests through stats.record and watch the memory."""
import os
import tracemalloc

import stats

HEADERS = {
    "Host": "127.0.0.1:8000",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0",
    "Accept": "application/json",
    "Accept-Language": "en-GB,en;q=0.9",
}

tracemalloc.start()
for block in range(1, 6):
    for _ in range(20_000):
        stats.record("/books/1", HEADERS)
    current, _ = tracemalloc.get_traced_memory()
    print(f"after {block * 20_000:>7,} requests: {current / 1_000_000:5.1f} MB")

biggest = tracemalloc.take_snapshot().statistics("lineno")[0]
frame = biggest.traceback[0]
print(f"Biggest line: {os.path.basename(frame.filename)}, line {frame.lineno}: "
      f"{biggest.size / 1_000_000:.1f} MB in {biggest.count:,} objects")
print("Top pages:", stats.top_pages())
