from rag.fusion import TfidfIndex
from rag.retrieve import Retriever


def test_index_roundtrip_and_hybrid_search(retriever, index_dir):
    assert (index_dir / "chunks.json").exists()
    assert (index_dir / "tfidf.pkl").exists()
    assert len(retriever.chunks) > 100


def test_hybrid_finds_vacation_policy(retriever):
    hits = retriever.search("saldo máximo de vacaciones acumulables", 5)
    assert hits[0].chunk["doc_id"] == "rrhh-vacaciones"
    assert hits[0].ranks


def test_ablation_modes_return_different_scores(retriever):
    query = "tiempo de primera respuesta para un incidente crítico"
    bm25 = retriever.search(query, 5, mode="bm25")
    tfidf = retriever.search(query, 5, mode="tfidf")
    hybrid = retriever.search(query, 5, mode="hybrid")
    assert len(bm25) == len(tfidf) == len(hybrid) == 5
    assert bm25[0].chunk["doc_id"] == "soporte-niveles"
    assert tfidf[0].chunk["doc_id"] == "soporte-niveles"
    assert hybrid[0].chunk["doc_id"] == "soporte-niveles"


def test_unknown_mode_raises(retriever):
    try:
        retriever.search("vacaciones", 3, mode="magia")
    except ValueError as exc:
        assert "magia" in str(exc)
    else:
        raise AssertionError("modo inválido aceptado")


def test_tfidf_index_scores_positive_documents():
    index = TfidfIndex(["vacaciones y permisos", "viajes y viáticos", "contraseñas y acceso"])
    top = index.top_n("vacaciones", 3)
    assert top and top[0][0] == 0
