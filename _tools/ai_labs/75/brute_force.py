"""Lab 1, step 2: search 100,000 books by comparing with every one."""
import math, time
import numpy as np
from vectors import make

vecs, queries = make()
print(f"{len(vecs):,} vectors of {vecs.shape[1]} numbers = {vecs.nbytes / 1e6:.0f} MB\n")

# The note 71 way, in plain Python: one book at a time.
q, rows = queries[0].tolist(), vecs[:5_000].tolist()
start = time.perf_counter()
scores = [sum(a * b for a, b in zip(q, row)) for row in rows]
ms = (time.perf_counter() - start) * 1000
print(f"Plain Python, 5,000 books: {ms:.0f} ms  -> 100,000 books: about {ms * 20:.0f} ms")

# NumPy does the same multiplications in fast compiled code, all at once.
start = time.perf_counter()
for q in queries:
    scores = vecs @ q                      # 100,000 dot products
    top10 = np.argpartition(-scores, 10)[:10]
ms = (time.perf_counter() - start) * 1000 / len(queries)
print(f"NumPy, 100,000 books:      {ms:.1f} ms per search")
print(f"NumPy, 10 million books:   about {ms * 100:.0f} ms per search (and {vecs.nbytes * 100 / 1e9:.0f} GB of memory)")
