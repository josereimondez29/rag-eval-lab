from pathlib import Path

from rag.chunking import MIN_TAIL_WORDS, OVERLAP_WORDS, WINDOW_WORDS, chunk_document, split_sections
from rag.ingest import CORPUS_DIR
from rag.text import tokenize

DOC = (CORPUS_DIR / "rrhh-vacaciones.md").read_text(encoding="utf-8")


def test_chunking_preserves_all_text():
    chunks = chunk_document("rrhh-vacaciones", DOC)
    recovered = set()
    for chunk in chunks:
        recovered.update(tokenize(chunk.text))
    body = DOC.split("\n", 1)[1]  # el título del documento no se indexa como chunk
    expected = set(tokenize(body))
    assert expected - recovered == set()


def test_chunk_ids_are_stable_and_unique():
    first = [c.id for c in chunk_document("rrhh-vacaciones", DOC)]
    second = [c.id for c in chunk_document("rrhh-vacaciones", DOC)]
    assert first == second
    assert len(first) == len(set(first))


def test_every_section_produces_chunks():
    title, sections = split_sections(DOC)
    chunks = chunk_document("rrhh-vacaciones", DOC)
    assert len(sections) >= 6
    headings = {c.section_title for c in chunks}
    assert all(heading in headings for heading, _ in sections)


def test_sliding_window_overlaps():
    long_section = "## 1. Prueba\n" + " ".join(f"palabra{i}" for i in range(200))
    chunks = chunk_document("prueba", f"# Prueba\n\n{long_section}")
    assert len(chunks) >= 3
    for previous, following in zip(chunks, chunks[1:]):
        assert len(set(previous.text.split()) & set(following.text.split())) >= OVERLAP_WORDS
    body_words = [w for c in chunks for w in c.text.split() if w.startswith("palabra")]
    assert all(f"palabra{i}" in body_words for i in range(200))


def test_chunk_respects_window_size():
    long_section = "## 1. Prueba\n" + " ".join(f"palabra{i}" for i in range(200))
    chunks = chunk_document("prueba", f"# Prueba\n\n{long_section}")
    for chunk in chunks:
        assert len(chunk.text.split()) <= WINDOW_WORDS + MIN_TAIL_WORDS + 10


def test_all_corpus_documents_chunk():
    files = sorted(Path(CORPUS_DIR).glob("*.md"))
    assert 15 <= len(files) <= 25
    for path in files:
        chunks = chunk_document(path.stem, path.read_text(encoding="utf-8"))
        assert chunks, path.name
        assert all(c.doc_id == path.stem for c in chunks)
