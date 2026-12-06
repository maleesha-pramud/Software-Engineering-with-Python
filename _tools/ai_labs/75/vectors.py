"""Make 100,000 fake 'book embeddings' that clump into topics, like real ones do.
Real embedding models give 384 to 3,072 numbers per text; we use 384."""
import numpy as np

def make(n=100_000, dims=384, topics=200, seed=0):
    rng = np.random.default_rng(seed)
    centers = rng.normal(size=(topics, dims))
    which = rng.integers(0, topics, size=n)
    vecs = centers[which] + rng.normal(scale=0.9, size=(n, dims))
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)  # length 1: dot = cosine
    queries = centers[rng.integers(0, topics, size=50)] + rng.normal(scale=0.9, size=(50, dims))
    queries /= np.linalg.norm(queries, axis=1, keepdims=True)
    return vecs.astype(np.float32), queries.astype(np.float32)
