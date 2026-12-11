"""Retrieval híbrido: BM25 + TF-IDF fusionados con RRF, más modos de ablación."""

import json
import os
import pickle
from dataclasses import dataclass
from pathlib import Path

from rag.bm25 import BM25
from rag.fusion import TfidfIndex, rrf
from rag.text import tokenize

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INDEX = ROOT / "data" / "index"


@dataclass
class Hit:
    chunk: dict
    score: float
    ranks: dict


class Retriever:
    def __init__(self, index_dir: Path | str | None = None, k_rrf: int = 60):
        self.index_dir = Path(index_dir or os.environ.get("RAG_INDEX_DIR", DEFAULT_INDEX))
        chunks_path = self.index_dir / "chunks.json"
        if not chunks_path.exists():
            raise FileNotFoundError(f"Índice no encontrado en {self.index_dir}. Ejecuta 'make index'.")

        self.chunks = json.loads(chunks_path.read_text(encoding="utf-8"))["chunks"]
        self.bm25 = BM25([tokenize(c["text"]) for c in self.chunks])
        # pickle seguro: el archivo lo genera rag/ingest.py en local, nunca se acepta de terceros
        with (self.index_dir / "tfidf.pkl").open("rb") as fh:
            saved = pickle.load(fh)
        self.tfidf = TfidfIndex(vectorizer=saved["vectorizer"], matrix=saved["matrix"])
        self.k_rrf = k_rrf

    def search(self, question: str, k: int = 5, mode: str = "hybrid") -> list[Hit]:
        n = max(k * 4, 20)
        q_tokens = tokenize(question)
        bm25_ranked = self.bm25.top_n(q_tokens, n)
        tfidf_ranked = self.tfidf.top_n(question, n)

        if mode == "bm25":
            fused = [(i, s) for i, s in bm25_ranked[:k]]
            ranks = {i: {"bm25": r + 1} for r, i in enumerate([i for i, _ in bm25_ranked])}
        elif mode == "tfidf":
            fused = [(i, s) for i, s in tfidf_ranked[:k]]
            ranks = {i: {"tfidf": r + 1} for r, i in enumerate([i for i, _ in tfidf_ranked])}
        elif mode == "hybrid":
            bm25_ids = [i for i, _ in bm25_ranked]
            tfidf_ids = [i for i, _ in tfidf_ranked]
            fused = rrf([bm25_ids, tfidf_ids], k=self.k_rrf)[:k]
            ranks = {}
            for i in bm25_ids:
                ranks.setdefault(i, {})["bm25"] = bm25_ids.index(i) + 1
            for i in tfidf_ids:
                ranks.setdefault(i, {})["tfidf"] = tfidf_ids.index(i) + 1
        else:
            raise ValueError(f"Modo desconocido: {mode}")

        return [Hit(chunk=self.chunks[i], score=score, ranks=ranks.get(i, {})) for i, score in fused]
