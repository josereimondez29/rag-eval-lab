"""Índice TF-IDF y fusión Reciprocal Rank Fusion."""

from typing import Iterable

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from rag.text import analyzer


class TfidfIndex:
    def __init__(self, texts: list[str] | None = None, vectorizer=None, matrix=None):
        if vectorizer is not None:
            self.vectorizer = vectorizer
            self.matrix = matrix
        else:
            self.vectorizer = TfidfVectorizer(analyzer=analyzer, sublinear_tf=True, min_df=1)
            self.matrix = self.vectorizer.fit_transform(texts or [])

    def top_n(self, query: str, n: int) -> list[tuple[int, float]]:
        q = self.vectorizer.transform([query])
        scores = np.asarray((self.matrix @ q.T).todense()).ravel()
        idx = np.argsort(-scores)[:n]
        return [(int(i), float(scores[i])) for i in idx if scores[i] > 0]


def rrf(rankings: Iterable[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Fusiona listas de índices ordenadas por relevancia. Empates se resuelven por índice menor."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking, start=1):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))
