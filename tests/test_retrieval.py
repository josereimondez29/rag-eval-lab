from rag.bm25 import BM25
from rag.fusion import rrf
from rag.text import tokenize

CORPUS = [
    ["gato", "duerme", "casa"],
    ["perro", "ladra", "fuerte"],
    ["panama", "exporta", "cafe"],
]


def test_bm25_ranks_relevant_document_first():
    bm25 = BM25(CORPUS)
    assert bm25.top_n(["perro", "ladra"], 3)[0][0] == 1


def test_bm25_ignores_unknown_terms():
    bm25 = BM25(CORPUS)
    assert bm25.top_n(["helicoptero"], 3) == []


def test_bm25_empty_query_returns_zero_scores():
    bm25 = BM25(CORPUS)
    assert bm25.scores([]) == [0.0, 0.0, 0.0]


def test_bm25_prefers_shorter_document_on_equal_term():
    bm25 = BM25([["cafe", "panama"], ["cafe", "panama", "exporta", "verde", "grano"]])
    assert bm25.top_n(["cafe"], 2)[0][0] == 0


def test_rrf_combines_two_rankings():
    fused = rrf([[0, 1, 2], [2, 3]])
    assert [idx for idx, _ in fused] == [2, 0, 1, 3]
    assert fused[0][1] > fused[1][1]


def test_rrf_rewards_documents_in_both_lists():
    fused = dict(rrf([[0, 1], [1, 2]]))
    assert fused[1] > fused[0] > fused[2]


def test_tokenizer_normalizes_accents_and_stopwords():
    assert tokenize("¿Cuántos días de VACACIONES?") == ["cuantos", "dias", "vacaciones"]
