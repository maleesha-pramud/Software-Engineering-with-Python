"""Split documents into chunks, turn chunks into vectors, find the best ones.
Works offline with TF-IDF; pass embed=llm.embed to use an AI embedding model."""
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


def chunk_fixed(text, size=200):
    """Cut every `size` characters, wherever that lands."""
    text = re.sub(r"\s+", " ", text)
    return [text[i:i + size] for i in range(0, len(text), size)]


def chunk_sections(text):
    """One chunk per '## ' section, with its heading kept as context."""
    parts = re.split(r"\n## ", text)
    return [("## " + p if i else p).strip() for i, p in enumerate(parts) if p.strip()][1:]


class Retriever:
    def __init__(self, chunks, embed=None):
        self.chunks, self.embed = chunks, embed
        if embed:
            v = np.array(embed(chunks))
            self.vecs = v / np.linalg.norm(v, axis=1, keepdims=True)
        else:
            self.tfidf = TfidfVectorizer(stop_words="english")
            self.vecs = self.tfidf.fit_transform(chunks)

    def search(self, question, k=3):
        if self.embed:
            q = np.array(self.embed([question])[0])
            scores = self.vecs @ (q / np.linalg.norm(q))
        else:
            scores = (self.vecs @ self.tfidf.transform([question]).T).toarray().ravel()
        best = np.argsort(-scores)[:k]
        return [(self.chunks[i], float(scores[i])) for i in best]
