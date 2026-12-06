---
title: Embeddings and Similarity
tags: [ai-engineering, embeddings, part-1]
aliases: [Embeddings and Similarity, Embeddings, Vectors, Cosine Similarity, TF-IDF, Books Like This]
---

# Embeddings and Similarity

← [[70 Evaluating Models]] · [[AI Engineering - Start Here|Home]] · **Next:** [[72 How LLMs Work]] → · [[Software Engineering Roadmap#AI and Machine Learning Engineering Path|Roadmap card]]

> [!abstract] After this note, you can
> Turn a book into a **vector** (a list of numbers), measure how close two vectors are with **cosine similarity**, and build Pagebound's **"books like this"** feature. You'll also see the limit of word-based vectors, which is why Part 3 uses AI-made **embeddings**.

> [!bug] Incident Card · Pagebound Season 3
> **Monday, 09:15.** Two complaints arrive in the same hour.
>
> A member searched for *"scary monster"* and got **nothing**, though we own *Frankenstein* and *Dracula*. Another searched *"adventure on the ocean"* and got **19 books**, including *Meditations* by Marcus Aurelius.
>
> And product wants a new box under every book: **"If you liked this, try..."**
>
> **Your job:** find out why search is so blunt, then teach Pagebound which books are *close* to each other.

## Lab 1 - Break It

*About 10 minutes.* This is how Pagebound's search works today: a book matches if it contains **any** word from the query.

> [!example]- keyword_search.py (new)
> %% embed _tools/ai_labs/71/keyword_search.py %%
> ```python
> """Lab 1: today's search matches exact words only."""
> import csv
>
> books = list(csv.DictReader(open("books.csv")))
>
> def search(query):
>     words = query.lower().split()
>     hits = [b["title"] for b in books
>             if any(w in (b["title"] + " " + b["description"]).lower().split() for w in words)]
>     print(f"{query!r}: {hits if hits else 'nothing found'}")
>
> search("vampire")
> search("scary monster")
> search("spooky")
> search("adventure on the ocean")
> ```

```text
$ python keyword_search.py
'vampire': ['Dracula']
'scary monster': nothing found
'spooky': nothing found
'adventure on the ocean': ['Wuthering Heights', 'The Strange Case of Dr Jekyll and Mr Hyde', 'The Picture of Dorian Gray', 'The Hound of the Baskervilles', 'The Moonstone', 'The Mysterious Affair at Styles', 'The Time Machine', 'The War of the Worlds', 'Twenty Thousand Leagues Under the Seas', 'Journey to the Centre of the Earth', 'The Count of Monte Cristo', 'Around the World in Eighty Days', 'The Call of the Wild', 'Moby-Dick', 'The Wonderful Wizard of Oz', 'The Secret Garden', 'A Tale of Two Cities', 'The Adventures of Tom Sawyer', 'Meditations']
```

> [!bug] Two problems
> 1. **No ranking.** "adventure on the ocean" matched almost everything, because almost every description contains "on" or "the". Every match counts the same.
> 2. **No meaning.** No description contains the word "scary", so *Frankenstein* never matches, though it is the most famous monster story there is.

## The Big Idea

### A book as a point

Imagine you score every book on two things, from 0 to 10: how **scary** it is, and how much **adventure** it has. Now each book is two numbers, a point on a map. A list of numbers like `[9, 4]` is called a **vector**.

> [!example]- hand_vectors.py (new)
> %% embed _tools/ai_labs/71/hand_vectors.py %%
> ```python
> """The Big Idea: a book as a list of numbers. Here we score two things by hand."""
> import math
>
> #                 scary  adventure   (0 = not at all, 10 = very)
> books = {"Dracula":            [9, 4],
>          "Frankenstein":       [8, 3],
>          "Treasure Island":    [3, 9],
>          "Moby-Dick":          [4, 8],
>          "Emma":               [0, 1]}
>
> def cosine(a, b):
>     dot = sum(x * y for x, y in zip(a, b))
>     size = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
>     return dot / size
>
> for title, vec in books.items():
>     print(f"Dracula vs {title:<16} {cosine(books['Dracula'], vec):.3f}")
> ```

```text
$ python hand_vectors.py
Dracula vs Dracula          1.000
Dracula vs Frankenstein     0.998
Dracula vs Treasure Island  0.674
Dracula vs Moby-Dick        0.772
Dracula vs Emma             0.406
```

![[ai-vector-space.svg]]

Books that are alike sit close together. **Cosine similarity** measures this by comparing the **direction** of the two arrows from the corner: 1.0 means the same direction, 0 means nothing in common. Its formula is short (multiply matching numbers and add them up, then divide by the two lengths), and you just wrote it in six lines of Python.

> [!tip] Where's the math?
> This is the core of **linear algebra** for AI engineers: vectors, the **dot product** (`sum(x * y ...)`), and length. That's most of what you need for Parts 1 to 3.

### Let the computer make the numbers

Scoring 30 books by hand is fine. Scoring 30,000 is not, and two numbers can't describe a book well. **TF-IDF** makes a vector from the words automatically. There is one number per word, and the number is big when this book uses a word a lot (**TF**, term frequency) and few other books use it (**IDF**, inverse document frequency). Common words like "the" and "on" get removed or tiny numbers, which fixes problem 1.

![[ai-tfidf.svg]]

A vector that stands for a thing, so that similar things get close vectors, is called an **embedding**. TF-IDF is a simple one. In Part 3 you'll use **learned** embeddings made by an AI model, which capture meaning, not just shared words.

## Lab 2 - Fix It

*About 15 minutes.* Build a vector for every book from its genre and description (the genre is added twice, so it counts more). Then rank books by cosine similarity.

> [!example]- similar.py (new)
> %% embed _tools/ai_labs/71/similar.py %%
> ```python
> """Lab 2: let the computer make the vectors (TF-IDF), then find books like this."""
> import csv
> from sklearn.feature_extraction.text import TfidfVectorizer
> from sklearn.metrics.pairwise import cosine_similarity
>
> books = list(csv.DictReader(open("books.csv")))
> texts = [f"{b['genre']} {b['genre']} {b['description']}" for b in books]
>
> vectorizer = TfidfVectorizer(stop_words="english")
> vectors = vectorizer.fit_transform(texts)          # one row of numbers per book
> print(f"Each book is now a vector of {vectors.shape[1]} numbers\n")
>
> def like(title, n=3):
>     i = next(k for k, b in enumerate(books) if b["title"] == title)
>     scores = cosine_similarity(vectors[i], vectors)[0]
>     best = sorted(range(len(books)), key=lambda k: -scores[k])
>     picks = [f"{books[k]['title']} ({scores[k]:.2f})" for k in best if k != i][:n]
>     print(f"Like {title}: " + ", ".join(picks))
>
> def search(query, n=3):
>     scores = cosine_similarity(vectorizer.transform([query]), vectors)[0]
>     best = sorted(range(len(books)), key=lambda k: -scores[k])[:n]
>     found = [f"{books[k]['title']} ({scores[k]:.2f})" for k in best if scores[k] > 0]
>     print(f"Search {query!r}: {found if found else 'nothing found'}")
>
> like("Dracula")
> like("Treasure Island")
> like("The Time Machine")
> print()
> search("scary monster")
> search("adventure on the ocean")
> search("spooky")
> ```

```text
$ python similar.py
Each book is now a vector of 203 numbers

Like Dracula: Frankenstein (0.25), The Strange Case of Dr Jekyll and Mr Hyde (0.23), The Picture of Dorian Gray (0.20)
Like Treasure Island: Around the World in Eighty Days (0.21), Moby-Dick (0.21), The Count of Monte Cristo (0.21)
Like The Time Machine: The War of the Worlds (0.39), Journey to the Centre of the Earth (0.38), Twenty Thousand Leagues Under the Seas (0.36)

Search 'scary monster': nothing found
Search 'adventure on the ocean': ['Treasure Island (0.27)', 'Around the World in Eighty Days (0.26)', 'Moby-Dick (0.26)']
Search 'spooky': nothing found
```

> [!success] Two wins
> "If you liked this" now works: every list makes sense. And "adventure on the ocean" gives three **ranked** results instead of 19 random ones.

> [!warning] One problem left
> "scary monster" and "spooky" still find nothing. TF-IDF only knows **words**, and none of our descriptions say "scary", "monster" or "spooky". A person knows that a *creature* someone runs from is a monster. Teaching a computer that takes a model trained on lots of text. That's an **AI embedding model**, and it's your first job in [[AI Engineering - Start Here#Part 3 - Ground it in your data|Part 3]].

![[ai-words-vs-meaning.svg]]

> [!info]- How fast is this?
> `similar.py` compares the query with **every** book: that's O(n), from [[16 Complexity Analysis]]. For 30 books, it's instant. For a million books with 1,000 numbers each, it's a billion multiplications per search. Note 75 shows **vector indexes** that skip most of the work, the same idea as the database indexes in [[51 Indexing]].

```bash
git add .
git commit -m "Books like this: TF-IDF vectors and cosine similarity"
git tag v3.1
```

```markdown
## 71 - Search was blunt, and no "books like this"
- **What broke:** "adventure on the ocean" matched 19 books; "scary monster" matched none.
- **Why:** Search matched any word, with no ranking and no idea of meaning.
- **Fix:** TF-IDF vectors + cosine similarity. Ranked results, and "books like this" works.
- **Still open:** meaning (scary ≈ horror). Needs learned embeddings (note 75).
```

> [!success] Boss check: release v3.1
> Part 1 is done. Pagebound now **predicts** late loans with a measured trade-off (notes 69-70) and **ranks** books by similarity (note 71). Everything ran on your own computer, with no AI key. Tag `v3.1`.

## Practice

**1. Compute it by hand.** Two books: A = `[1, 0]`, B = `[0, 1]`. What is their cosine similarity, and what does it mean?

> [!example]- Answer to question 1
> Dot product = 1×0 + 0×1 = **0**, so the cosine is 0. They point in completely different directions: nothing in common on these two scores.

**2. Direction, not size.** Book C is `[2, 2]` and book D is `[8, 8]`. Their cosine is 1.0. Why, and is that what we want?

> [!example]- Answer to question 2
> They point the same way, just with different lengths, so cosine says "same". Usually that's what we want: a long description and a short one about the same topic should match. Cosine ignores length on purpose.

**3. Why IDF?** In TF-IDF, why should the word "the" get a tiny number, and "vampire" a big one?

> [!example]- Answer to question 3
> "the" is in almost every description, so it tells you nothing about what makes a book special. "vampire" is in only one, so it says a lot. IDF scores rarity.

**4. Which approach?** For each, pick keyword search, TF-IDF, or learned embeddings: (a) finding a book by its exact ISBN, (b) "books like this" for 30 titles, (c) a member types "a sad story about a dog".

> [!example]- Answer to question 4
> (a) **Exact match** (plain keyword search, or a database lookup): no meaning needed. (b) **TF-IDF** is enough, and it's free and fast. (c) **Learned embeddings**: the words "sad" and "dog" may not appear in *The Call of the Wild*'s description, but the meaning is close.

**5. Roadmap exercise.** In `similar.py`, add `like("Pride and Prejudice")`. Are the results sensible? Why do you think so?

> [!example]- Answer to question 5
> You get `Jane Eyre (0.24), Emma (0.22), Wuthering Heights (0.22)`: the other **romance** books. It looks sensible, but look why: *Pride and Prejudice*'s description shares almost no words with theirs. The match comes from the **genre** word "romance", which we added twice. Without the genre, TF-IDF would have little to go on. That's another reason to want embeddings that understand meaning.

## Can You Do This?

- [ ] Explain what a vector and an embedding are
- [ ] Compute cosine similarity, by hand and in code
- [ ] Explain TF and IDF in one sentence each
- [ ] Build "books like this" with TF-IDF
- [ ] Explain why word-based vectors miss meaning
- [ ] Say why comparing with every item gets slow, and what fixes it

## Summary

> [!success] Remember
> - A **vector** is a list of numbers. An **embedding** is a vector that stands for a thing, where similar things get close vectors.
> - **Cosine similarity** compares directions: 1.0 = same, 0 = nothing shared.
> - **TF-IDF** makes vectors from words, and makes rare words count more.
> - Word vectors miss **meaning**. AI embedding models capture it (Part 3).
> - Comparing with everything is O(n). Big systems use **vector indexes**.

**Next:** [[72 How LLMs Work]]: the model that writes text, one token at a time.
