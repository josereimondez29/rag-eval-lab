"""Ingesta: corpus markdown -> chunks -> índice persistido en data/index/."""

import json
import pickle
from pathlib import Path

from rag.chunking import Chunk, chunk_document
from rag.fusion import TfidfIndex
from rag.text import tokenize

ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT / "data" / "corpus"
INDEX_DIR = ROOT / "data" / "index"


def build_index(corpus_dir: Path = CORPUS_DIR, index_dir: Path = INDEX_DIR) -> list[Chunk]:
    files = sorted(corpus_dir.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No hay documentos markdown en {corpus_dir}")

    chunks: list[Chunk] = []
    for path in files:
        chunks.extend(chunk_document(path.stem, path.read_text(encoding="utf-8")))
    if not chunks:
        raise ValueError("El corpus no produjo chunks")

    index_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "documents": len(files),
        "chunks": [c.to_dict() for c in chunks],
    }
    (index_dir / "chunks.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    tfidf = TfidfIndex([c.text for c in chunks])
    with (index_dir / "tfidf.pkl").open("wb") as fh:
        pickle.dump({"vectorizer": tfidf.vectorizer, "matrix": tfidf.matrix}, fh)

    return chunks


def main() -> None:
    chunks = build_index()
    docs = len({c.doc_id for c in chunks})
    print(f"Indexados {len(chunks)} chunks de {docs} documentos en {INDEX_DIR}")


if __name__ == "__main__":
    main()
