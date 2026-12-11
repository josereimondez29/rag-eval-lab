"""Métricas de evaluación del retrieval y de la respuesta."""

from rag.text import content_tokens


def recall_at_k(ranked_docs: list[str], expected_doc: str, k: int) -> float:
    return 1.0 if expected_doc in ranked_docs[:k] else 0.0


def reciprocal_rank(ranked_docs: list[str], expected_doc: str) -> float:
    for i, doc in enumerate(ranked_docs, start=1):
        if doc == expected_doc:
            return 1.0 / i
    return 0.0


def citation_precision(cited: list[str], expected_doc: str, expected_section: str | None = None) -> float:
    """Proporción de citas que apuntan al fragmento esperado. Sin citas = 0."""
    if not cited:
        return 0.0
    target = f"{expected_doc}#{expected_section}" if expected_section else expected_doc
    hits = sum(1 for cid in cited if cid == target or (expected_section is None and cid.startswith(f"{expected_doc}#")))
    return hits / len(cited)


def groundedness(answer_text: str, context_text: str) -> float:
    """Fracción de tokens de contenido de la respuesta presentes en el contexto recuperado."""
    toks = content_tokens(answer_text)
    if not toks:
        return 0.0
    support = set(content_tokens(context_text))
    return sum(1 for t in toks if t in support) / len(toks)
