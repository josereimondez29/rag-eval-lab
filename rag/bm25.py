"""BM25 Okapi sin dependencias externas."""

import math
from collections import Counter


class BM25:
    def __init__(self, corpus_tokens: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.docs = [Counter(tokens) for tokens in corpus_tokens]
        self.lengths = [len(tokens) for tokens in corpus_tokens]
        self.n = len(self.docs)
        self.avg_len = (sum(self.lengths) / self.n) if self.n else 0.0
        df: Counter = Counter()
        for doc in self.docs:
            df.update(doc.keys())
        self.idf = {
            term: math.log(1 + (self.n - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def scores(self, query_tokens: list[str]) -> list[float]:
        out = [0.0] * self.n
        if not self.n or not query_tokens or not self.avg_len:
            return out
        for term in set(query_tokens):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, doc in enumerate(self.docs):
                tf = doc.get(term, 0)
                if not tf:
                    continue
                norm = 1 - self.b + self.b * self.lengths[i] / self.avg_len
                out[i] += idf * tf * (self.k1 + 1) / (tf + self.k1 * norm)
        return out

    def top_n(self, query_tokens: list[str], n: int) -> list[tuple[int, float]]:
        scored = [(i, s) for i, s in enumerate(self.scores(query_tokens)) if s > 0]
        scored.sort(key=lambda x: (-x[1], x[0]))
        return scored[:n]
