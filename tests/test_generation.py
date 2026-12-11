from rag.generate import CITATION_RE, answer_offline, citation_id
from rag.metrics import citation_precision, groundedness, recall_at_k, reciprocal_rank


def test_recall_and_mrr():
    docs = ["b", "a", "c"]
    assert recall_at_k(docs, "a", 3) == 1.0
    assert recall_at_k(docs, "z", 3) == 0.0
    assert reciprocal_rank(docs, "a") == 0.5
    assert reciprocal_rank(docs, "z") == 0.0


def test_citation_precision_requires_expected_section():
    assert citation_precision(["d#s1"], "d", "s1") == 1.0
    assert citation_precision(["d#s1", "d#s2"], "d", "s1") == 0.5
    assert citation_precision([], "d", "s1") == 0.0


def test_groundedness_detects_unsupported_text():
    context = "los viajes internacionales requieren aprobacion de la direccion"
    assert groundedness("los viajes requieren aprobacion", context) == 1.0
    assert groundedness("el presupuesto lunar es ilimitado", context) < 0.5


def test_offline_answer_cites_only_retrieved_chunks(retriever):
    hits = retriever.search("¿Cuántos días de vacaciones se acumulan por mes?", 5)
    result = answer_offline("¿Cuántos días de vacaciones se acumulan por mes?", hits)
    allowed = {citation_id(h) for h in hits}
    cited = set(CITATION_RE.findall(result.respuesta))
    assert cited
    assert {f"{doc}#{sec}" for doc, sec in cited} <= allowed
    assert {f"{c['doc']}#{c['seccion']}" for c in result.citas} <= allowed
    assert result.citas


def test_offline_answer_without_hits_invents_nothing():
    result = answer_offline("¿Cuál es la política de viajes a Marte?", [])
    assert result.citas == []
    assert CITATION_RE.findall(result.respuesta) == []
    assert "No encontré soporte" in result.respuesta


def test_offline_answer_is_verbatim_from_context(retriever):
    question = "¿Cuál es el viático diario en Panamá?"
    hits = retriever.search(question, 3)
    result = answer_offline(question, hits)
    chunk_text = " ".join(" ".join(h.chunk["text"].split()) for h in hits)
    body = result.respuesta.split(":", 1)[1].rsplit("[", 1)[0].strip()
    assert body in chunk_text
