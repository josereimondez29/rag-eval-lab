"""Banco de evaluación reproducible: recall@k, MRR, precisión de citas y groundedness."""

import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

from rag.config import llm_config
from rag.generate import CITATION_RE, answer_llm, answer_offline
from rag.metrics import citation_precision, groundedness, recall_at_k, reciprocal_rank
from rag.retrieve import Retriever

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS = ROOT / "data" / "eval" / "preguntas.jsonl"
RESULTS = ROOT / "results.json"
SUPPORT_THRESHOLD = 0.6


def load_questions() -> list[dict]:
    rows = []
    for line in QUESTIONS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def evaluate(k: int = 5, modes: tuple[str, ...] = ("bm25", "tfidf", "hybrid"), use_llm: bool = False) -> dict:
    retriever = Retriever()
    questions = load_questions()
    cfg = llm_config() if use_llm else None

    per_mode = {mode: {"recall@3": [], "recall@5": [], "mrr": []} for mode in modes}
    precisions, grounds, failures = [], [], []

    for q in questions:
        for mode in modes:
            hits = retriever.search(q["pregunta"], k=k, mode=mode)
            docs = [h.chunk["doc_id"] for h in hits]
            per_mode[mode]["recall@3"].append(recall_at_k(docs, q["doc"], 3))
            per_mode[mode]["recall@5"].append(recall_at_k(docs, q["doc"], 5))
            per_mode[mode]["mrr"].append(reciprocal_rank(docs, q["doc"]))
            if mode == "hybrid" and q["doc"] not in docs[:5]:
                failures.append({"id": q["id"], "pregunta": q["pregunta"], "esperado": q["doc"], "recuperado": docs[:5]})

        hits = retriever.search(q["pregunta"], k=k, mode="hybrid")
        result = answer_llm(q["pregunta"], hits, cfg) if use_llm else answer_offline(q["pregunta"], hits)
        cited = [f"{c['doc']}#{c['seccion']}" for c in result.citas]
        precisions.append(citation_precision(cited, q["doc"], q.get("seccion")))
        context = "\n".join(h.chunk["text"] for h in hits)
        # la cita es metadato, no afirmación: se excluye del cálculo de soporte
        grounds.append(groundedness(CITATION_RE.sub("", result.respuesta), context))

    hybrid = per_mode["hybrid"]
    metrics = {
        "recall@3": statistics.fmean(hybrid["recall@3"]),
        "recall@5": statistics.fmean(hybrid["recall@5"]),
        "mrr": statistics.fmean(hybrid["mrr"]),
        "precision_citas": statistics.fmean(precisions),
        "groundedness": statistics.fmean(grounds),
        "tasa_sin_soporte": sum(1 for g in grounds if g < SUPPORT_THRESHOLD) / len(grounds),
    }
    ablation = {
        mode: {
            "recall@3": statistics.fmean(v["recall@3"]),
            "recall@5": statistics.fmean(v["recall@5"]),
            "mrr": statistics.fmean(v["mrr"]),
        }
        for mode, v in per_mode.items()
    }

    return {
        "meta": {
            "preguntas": len(questions),
            "chunks": len(retriever.chunks),
            "documentos": len({c["doc_id"] for c in retriever.chunks}),
            "k": k,
            "modo_generacion": "llm" if use_llm else "extractivo",
            "umbral_soporte": SUPPORT_THRESHOLD,
            "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        },
        "metrics": {key: round(value, 4) for key, value in metrics.items()},
        "ablation": {mode: {k2: round(v2, 4) for k2, v2 in vals.items()} for mode, vals in ablation.items()},
        "fallos": failures,
    }


def print_report(data: dict) -> None:
    m = data["metrics"]
    meta = data["meta"]
    print(f"\nBanco: {meta['preguntas']} preguntas · {meta['chunks']} chunks · {meta['documentos']} documentos")
    print(f"Generación: {meta['modo_generacion']} · umbral de soporte: {meta['umbral_soporte']}\n")
    print(f"{'Métrica':<24}{'Valor':>8}")
    print("-" * 32)
    for key in ("recall@3", "recall@5", "mrr", "precision_citas", "groundedness", "tasa_sin_soporte"):
        print(f"{key:<24}{m[key]:>8.3f}")
    print(f"\n{'Ablación':<12}{'R@3':>8}{'R@5':>8}{'MRR':>8}")
    print("-" * 36)
    for mode, vals in data["ablation"].items():
        print(f"{mode:<12}{vals['recall@3']:>8.3f}{vals['recall@5']:>8.3f}{vals['mrr']:>8.3f}")
    if data["fallos"]:
        print(f"\nFuera del top 5: {len(data['fallos'])} preguntas")
    else:
        print("\nTodas las preguntas tienen su documento en el top 5.")


def main() -> None:
    data = evaluate(use_llm="--llm" in sys.argv)
    RESULTS.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print_report(data)
    print(f"\nResultados escritos en {RESULTS}")


if __name__ == "__main__":
    main()
