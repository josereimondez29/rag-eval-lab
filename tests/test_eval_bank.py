import json
from pathlib import Path

from rag.ingest import CORPUS_DIR

QUESTIONS = Path(__file__).resolve().parent.parent / "data" / "eval" / "preguntas.jsonl"


def load():
    return [json.loads(line) for line in QUESTIONS.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_bank_has_forty_well_formed_pairs():
    rows = load()
    assert len(rows) == 40
    assert len({r["id"] for r in rows}) == 40
    for row in rows:
        assert row["pregunta"] and row["doc"] and row["seccion"] and row["evidencia"]


def test_every_question_points_to_real_evidence():
    corpus = {p.stem: " ".join(p.read_text(encoding="utf-8").split()) for p in CORPUS_DIR.glob("*.md")}
    rows = load()
    assert {r["doc"] for r in rows} == set(corpus)
    for row in rows:
        assert row["evidencia"] in corpus[row["doc"]], row["id"]


def test_questions_cover_all_areas():
    rows = load()
    prefixes = {r["doc"].split("-")[0] for r in rows}
    assert prefixes == {"rrhh", "seg", "compras", "soporte"}
