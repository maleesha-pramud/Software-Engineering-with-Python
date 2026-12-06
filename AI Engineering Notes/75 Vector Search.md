---
title: Vector Search
tags: [ai-engineering, embeddings, search, part-3]
aliases: [Vector Search, Semantic Search, Vector Index, Vector Database, ANN, Approximate Nearest Neighbour, IVF]
---

# Vector Search

← [[74 LLM Calls in Production]] · [[AI Engineering - Start Here|Home]] · **Next:** [[76 RAG - Ask the Librarian]] → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Search by **meaning** with an AI embedding model, so "scary monster" finds *Frankenstein*. Then you'll make it fast at scale with a **vector index**, and measure the trade-off it makes: far less work for a tiny loss in **recall**.

> [!bug] Incident Card · Pagebound Season 3
> **Thursday, 11:00.** Two pieces of news. First, "scary monster" still finds nothing (the problem left open in [[71 Embeddings and Similarity]]). Second, the four libraries are merging catalogs and adding e-books: soon **100,000 titles**, and the search box must still feel instant.
>
> **Your job:** make search understand meaning, then make it fast for 100,000 books.

## Lab 1 - Break It

*About 15 minutes.*

### Step 1: search by meaning

An **embedding model** is an AI model trained on huge amounts of text to turn any text into a vector, so that texts with similar **meaning** get close vectors, even with no shared words. `llm.embed()` calls one. We save the vectors to a file, so each book is paid for only once (the caching habit from [[74 LLM Calls in Production]]).

> [!example]- semantic_search.py (new)
> %% embed _tools/ai_labs/75/semantic_search.py %%
> ```python
> """Lab 1 step 1, and Lab 2: search by meaning with an AI embedding model.
> Embeddings are saved to book_vectors.json, so we pay for each book only once."""
> import csv, json, os
> import numpy as np
> import llm
>
> books = list(csv.DictReader(open("books.csv")))
> CACHE = "book_vectors.json"
>
> if os.path.exists(CACHE):
>     vecs = np.array(json.load(open(CACHE)))
> else:
>     texts = [f"{b['title']}. {b['genre']}. {b['description']}" for b in books]
>     vecs = np.array(llm.embed(texts))                 # one API call for all 30
>     json.dump(vecs.tolist(), open(CACHE, "w"))
> vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
> print(f"{len(vecs)} books, {vecs.shape[1]} numbers each\n")
>
> def search(query, n=3):
>     q = np.array(llm.embed([query])[0])
>     q /= np.linalg.norm(q)
>     scores = vecs @ q
>     best = np.argsort(-scores)[:n]
>     print(f"{query!r}: " + ", ".join(f"{books[i]['title']} ({scores[i]:.2f})" for i in best))
>
> for query in ["scary monster", "spooky", "a sad story about a dog",
>               "adventure on the ocean", "how to live a calm life"]:
>     search(query)
> ```

```text
$ python semantic_search.py
<!-- OUTPUT: semantic_search -->
(Not run yet: waiting for a free API key. The real output goes here.)
```

![[ai-semantic-map.svg]]

That fixes meaning. But each search compares the query with **every** book. With 30 books that's nothing. What about 100,000?

### Step 2: compare with everything, at scale

We don't have 100,000 real books, so we make 100,000 fake embeddings that clump into topics, the way real ones do. No key needed.

> [!example]- vectors.py (new)
> %% embed _tools/ai_labs/75/vectors.py %%
> ```python
> """Make 100,000 fake 'book embeddings' that clump into topics, like real ones do.
> Real embedding models give 384 to 3,072 numbers per text; we use 384."""
> import numpy as np
>
> def make(n=100_000, dims=384, topics=200, seed=0):
>     rng = np.random.default_rng(seed)
>     centers = rng.normal(size=(topics, dims))
>     which = rng.integers(0, topics, size=n)
>     vecs = centers[which] + rng.normal(scale=0.9, size=(n, dims))
>     vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)  # length 1: dot = cosine
>     queries = centers[rng.integers(0, topics, size=50)] + rng.normal(scale=0.9, size=(50, dims))
>     queries /= np.linalg.norm(queries, axis=1, keepdims=True)
>     return vecs.astype(np.float32), queries.astype(np.float32)
> ```

> [!example]- brute_force.py (new)
> %% embed _tools/ai_labs/75/brute_force.py %%
> ```python
> """Lab 1, step 2: search 100,000 books by comparing with every one."""
> import math, time
> import numpy as np
> from vectors import make
>
> vecs, queries = make()
> print(f"{len(vecs):,} vectors of {vecs.shape[1]} numbers = {vecs.nbytes / 1e6:.0f} MB\n")
>
> # The note 71 way, in plain Python: one book at a time.
> q, rows = queries[0].tolist(), vecs[:5_000].tolist()
> start = time.perf_counter()
> scores = [sum(a * b for a, b in zip(q, row)) for row in rows]
> ms = (time.perf_counter() - start) * 1000
> print(f"Plain Python, 5,000 books: {ms:.0f} ms  -> 100,000 books: about {ms * 20:.0f} ms")
>
> # NumPy does the same multiplications in fast compiled code, all at once.
> start = time.perf_counter()
> for q in queries:
>     scores = vecs @ q                      # 100,000 dot products
>     top10 = np.argpartition(-scores, 10)[:10]
> ms = (time.perf_counter() - start) * 1000 / len(queries)
> print(f"NumPy, 100,000 books:      {ms:.1f} ms per search")
> print(f"NumPy, 10 million books:   about {ms * 100:.0f} ms per search (and {vecs.nbytes * 100 / 1e9:.0f} GB of memory)")
> ```

```text
$ python brute_force.py
100,000 vectors of 384 numbers = 154 MB

Plain Python, 5,000 books: 52 ms  -> 100,000 books: about 1041 ms
NumPy, 100,000 books:      3.1 ms per search
NumPy, 10 million books:   about 312 ms per search (and 15 GB of memory)
```

*Your times will differ; the ratios won't.*

> [!bug] It grows with the catalog
> Plain Python takes about a second per search. **NumPy** (a library for fast number crunching) is over 300 times faster, so 100,000 books is fine. But the work still grows in a straight line, O(n), from [[16 Complexity Analysis]]. At 10 million items it's a third of a second per search, for every member, plus 15 GB of memory.

## The Big Idea

### Exact search vs a vector index

Comparing with every vector is **exact** search. It always finds the true closest ones, but the work grows with the data. It's the vector version of a **full table scan**. And you already know the fix for a table scan: an **index** ([[51 Indexing]]).

A **vector index** does some work up front so that each search can skip most vectors. A simple, widely used kind is **IVF** (inverted file index):

1. **Once:** group all vectors into clusters (here, 300), and remember each cluster's centre.
2. **Per search:** compare the query with the 300 centres, pick the nearest few (`nprobe`), and only check the books in those clusters.

![[ai-ivf.svg]]

### The catch: approximate

The true best match might sit just over the edge, in a cluster you didn't check. So a vector index is **approximate**: it's called **ANN**, approximate nearest neighbour search. You measure the loss with **recall**: of the true top 10, how many did the index find? (The same idea of recall as in [[70 Evaluating Models]].) `nprobe` is your dial: higher means slower, and closer to exact.

> [!info] Vector databases
> A **vector database** stores vectors with an index like this, plus filters ("only available books"), updates and persistence. Examples: pgvector (a PostgreSQL extension, a good first choice if you already use Postgres), Qdrant, Weaviate, Milvus and FAISS (a library). They use cleverer indexes than our IVF (for example **HNSW**, a graph you walk towards the query), but the trade-off is the same: speed for a little recall.

## Lab 2 - Fix It

*About 15 minutes.* Build the IVF index with k-means clustering from scikit-learn (the same library as note 69), then try several `nprobe` values.

> [!example]- ivf.py (new)
> %% embed _tools/ai_labs/75/ivf.py %%
> ```python
> """Lab 2: a vector index. Group vectors into clusters once; then search only the
> few clusters nearest the query. Faster, but it can miss a few (approximate)."""
> import time
> import numpy as np
> from sklearn.cluster import MiniBatchKMeans
> from vectors import make
>
> vecs, queries = make()
>
> start = time.perf_counter()
> kmeans = MiniBatchKMeans(n_clusters=300, random_state=0, n_init=3).fit(vecs)
> centroids = kmeans.cluster_centers_.astype(np.float32)
> lists = [np.where(kmeans.labels_ == c)[0] for c in range(300)]   # cluster -> book ids
> print(f"Built the index: 300 clusters in {time.perf_counter() - start:.1f} s (done once)\n")
>
> def exact_top10(q):
>     return set(np.argpartition(-(vecs @ q), 10)[:10])
>
> def ivf_top10(q, nprobe):
>     near = np.argpartition(-(centroids @ q), nprobe)[:nprobe]      # nearest clusters
>     ids = np.concatenate([lists[c] for c in near])                  # only their books
>     if len(ids) <= 10:
>         return set(ids), len(ids)
>     best = ids[np.argpartition(-(vecs[ids] @ q), 10)[:10]]
>     return set(best), len(ids)
>
> truth = [exact_top10(q) for q in queries]
> start = time.perf_counter()
> for q in queries:
>     exact_top10(q)
> exact_ms = (time.perf_counter() - start) * 1000 / len(queries)
> print(f"exact      : {exact_ms:5.2f} ms per search, checks 100,000 books, recall 100%")
>
> for nprobe in [1, 2, 4, 8, 16]:
>     start, found, checked = time.perf_counter(), 0, 0
>     for q, t in zip(queries, truth):
>         got, n = ivf_top10(q, nprobe)
>         found += len(got & t)
>         checked += n
>     ms = (time.perf_counter() - start) * 1000 / len(queries)
>     print(f"nprobe {nprobe:>3} : {ms:5.2f} ms per search, checks {checked // len(queries):>6,} books, "
>           f"recall {found / (10 * len(queries)):.0%}")
> ```

```text
$ python ivf.py
Built the index: 300 clusters in 6.3 s (done once)

exact      :  3.10 ms per search, checks 100,000 books, recall 100%
nprobe   1 :  0.25 ms per search, checks    404 books, recall 80%
nprobe   2 :  0.40 ms per search, checks    572 books, recall 98%
nprobe   4 :  0.45 ms per search, checks    764 books, recall 100%
nprobe   8 :  0.85 ms per search, checks  1,568 books, recall 100%
nprobe  16 :  2.07 ms per search, checks  3,740 books, recall 100%
```

![[ai-index-tradeoff.svg]]

> [!success] About 130 times fewer books checked
> With `nprobe 4`, each search checks 764 books instead of 100,000, and still finds the true top 10 every time on these queries. `nprobe 1` is fastest but misses 1 in 5. We pick **nprobe 4**.

Look at `nprobe 16`, though: it checks 3,740 books and takes 2.07 ms, close to exact search's 3.10 ms. Python overhead per cluster adds up. Real vector databases do this in fast compiled code, so the saving holds at much larger scales.

> [!warning] When NOT to bother
> For Pagebound's 30 books, or even 100,000 with NumPy, exact search is fine and simpler, with no index to build or keep up to date. Reach for an index when exact search is measurably too slow ([[62 Scalability]]: measure first).

```bash
git add .
git commit -m "Semantic search with embeddings; IVF index tested at 100k vectors"
```

```markdown
## 75 - "scary monster" found nothing; catalog growing to 100,000
- **What broke:** word-based search missed meaning; exact search grows O(n).
- **Fix:** AI embeddings (cached to a file) for meaning; IVF index for scale.
- **Measured:** nprobe 4 checks 764 of 100,000 vectors with 100% recall@10 (synthetic data).
- **Decision:** exact search until it's measurably slow; then a vector index.
```

## Practice

**1. Exact or index?** For each, choose exact search or a vector index: (a) 5,000 support articles, (b) 50 million product photos, (c) "books like this" for 30 books.

> [!example]- Answer to question 1
> (a) **Exact**: a few milliseconds with NumPy. (b) **Index**: exact search would be far too slow and big. (c) **Exact**, easily.

**2. Read the table.** Why does recall go up as `nprobe` goes up?

> [!example]- Answer to question 2
> With more clusters checked, it's less likely that one of the true top 10 sits in a cluster you skipped. At `nprobe = 300` you'd check every cluster, which is exact search again.

**3. Cost of embeddings.** You embed 100,000 book descriptions of about 60 tokens each. Why save the vectors instead of making them again on every start?

> [!example]- Answer to question 3
> That's about 6 million tokens each time, which costs money (or free-tier quota) and takes minutes. Descriptions rarely change, so embed each book **once** and store the vector. Only re-embed books that changed, or all of them if you switch to a different embedding model: vectors from different models can't be compared.

**4. Same model.** Why must the query be embedded with the **same** model as the books?

> [!example]- Answer to question 4
> Each model has its own "map". Position 17 in one model's vector means nothing in another's, and even the length can differ. Comparing across models is like comparing GPS coordinates with street numbers.

**5. Roadmap exercise.** In `ivf.py`, change `n_clusters=300` to `100`. What happens to the books checked and the recall at `nprobe 1`? Explain why.

> [!example]- Answer to question 5
> One real run gave `nprobe 1: 0.99 ms per search, checks 1,235 books, recall 90%` (was 404 books and 80%). Fewer, bigger clusters mean each probe checks more books (slower), but recall goes **up**, because a big cluster holds more of the true neighbours. More clusters means smaller, faster probes, with more risk of missing one.

## Can You Do This?

- [ ] Explain what an embedding model does, and why it finds meaning
- [ ] Cache embeddings so each item is paid for once
- [ ] Explain why exact vector search is O(n)
- [ ] Describe how an IVF index works in two steps
- [ ] Measure recall@10 for an approximate index
- [ ] Decide when an index is worth it

## Summary

> [!success] Remember
> - **Embedding models** give close vectors to texts with close **meaning**.
> - **Exact** search compares with everything: correct, but O(n).
> - A **vector index** (IVF, HNSW) checks a small part: fast, but **approximate**.
> - Measure the loss with **recall**. Tune with `nprobe`.
> - Index only when exact search is **measurably** too slow.

**Next:** [[76 RAG - Ask the Librarian]]: use search to give the model the right facts.
