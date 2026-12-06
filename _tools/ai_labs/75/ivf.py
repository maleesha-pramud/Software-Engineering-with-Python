"""Lab 2: a vector index. Group vectors into clusters once; then search only the
few clusters nearest the query. Faster, but it can miss a few (approximate)."""
import time
import numpy as np
from sklearn.cluster import MiniBatchKMeans
from vectors import make

vecs, queries = make()

start = time.perf_counter()
kmeans = MiniBatchKMeans(n_clusters=300, random_state=0, n_init=3).fit(vecs)
centroids = kmeans.cluster_centers_.astype(np.float32)
lists = [np.where(kmeans.labels_ == c)[0] for c in range(300)]   # cluster -> book ids
print(f"Built the index: 300 clusters in {time.perf_counter() - start:.1f} s (done once)\n")

def exact_top10(q):
    return set(np.argpartition(-(vecs @ q), 10)[:10])

def ivf_top10(q, nprobe):
    near = np.argpartition(-(centroids @ q), nprobe)[:nprobe]      # nearest clusters
    ids = np.concatenate([lists[c] for c in near])                  # only their books
    if len(ids) <= 10:
        return set(ids), len(ids)
    best = ids[np.argpartition(-(vecs[ids] @ q), 10)[:10]]
    return set(best), len(ids)

truth = [exact_top10(q) for q in queries]
start = time.perf_counter()
for q in queries:
    exact_top10(q)
exact_ms = (time.perf_counter() - start) * 1000 / len(queries)
print(f"exact      : {exact_ms:5.2f} ms per search, checks 100,000 books, recall 100%")

for nprobe in [1, 2, 4, 8, 16]:
    start, found, checked = time.perf_counter(), 0, 0
    for q, t in zip(queries, truth):
        got, n = ivf_top10(q, nprobe)
        found += len(got & t)
        checked += n
    ms = (time.perf_counter() - start) * 1000 / len(queries)
    print(f"nprobe {nprobe:>3} : {ms:5.2f} ms per search, checks {checked // len(queries):>6,} books, "
          f"recall {found / (10 * len(queries)):.0%}")
