"""Generación con citas obligatorias: proveedor OpenAI-compatible o modo extractivo offline."""

import json
import re
import urllib.request
from dataclasses import dataclass, field

from rag.config import LLMConfig, llm_config
from rag.retrieve import Hit
from rag.text import content_tokens, sentences, tokenize

CITATION_RE = re.compile(r"\[([a-z0-9-]+)#([a-z0-9-]+)\]")
MAX_CONTEXT_CHARS = 1200


@dataclass
class Answer:
    respuesta: str
    citas: list[dict] = field(default_factory=list)
    modo: str = "extractivo"


def citation_id(hit: Hit) -> str:
    return f"{hit.chunk['doc_id']}#{hit.chunk['section']}"


def _citation(hit: Hit) -> dict:
    return {
        "doc": hit.chunk["doc_id"],
        "seccion": hit.chunk["section"],
        "titulo": hit.chunk["section_title"],
        "chunk_id": hit.chunk["id"],
        "fragmento": hit.chunk["text"][:280],
        "score": round(hit.score, 6),
    }


def _best_sentence(hit: Hit, q_tokens: set[str]) -> str | None:
    best, best_score = None, 0.0
    for sentence in sentences(hit.chunk["text"]):
        toks = set(content_tokens(sentence))
        if not toks:
            continue
        overlap = len(toks & q_tokens) / (len(q_tokens) or 1)
        score = overlap + 0.1 * min(len(toks), 25) / 25
        if score > best_score:
            best, best_score = sentence, score
    return best


def answer_offline(question: str, hits: list[Hit], max_frases: int = 1) -> Answer:
    """Compone la respuesta con frases literales del chunk mejor rankeado. Ninguna cita fuera del retrieval."""
    if not hits:
        return Answer(
            respuesta="No encontré soporte documental para esta pregunta en el corpus.",
            citas=[],
            modo="extractivo",
        )

    q_tokens = set(tokenize(question))
    q_numbers = set(re.findall(r"\d+(?:[.,]\d+)*", question))
    hit = next((h for h in hits if _best_sentence(h, q_tokens)), hits[0])
    cid = citation_id(hit)
    body = hit.chunk["text"].split("\n", 1)[-1]
    candidates = sentences(body)

    def score(item):
        pos, sentence = item
        toks = set(content_tokens(sentence))
        overlap = len(toks & q_tokens) / (len(q_tokens) or 1)
        exact_number = 1.0 if q_numbers & set(re.findall(r"\d+(?:[.,]\d+)*", sentence)) else 0.0
        return (-(overlap + 0.4 * exact_number), pos)

    ranked = sorted(enumerate(candidates), key=score)
    chosen = sorted([item for item in ranked[:max_frases] if score(item)[0] < 0], key=lambda x: x[0])

    if not chosen:
        chosen = [(0, candidates[0] if candidates else hit.chunk["section_title"])]
    body_text = " ".join(f"{sentence} [{cid}]" for _, sentence in chosen)

    return Answer(respuesta=f"Según la documentación: {body_text}", citas=[_citation(hit)], modo="extractivo")


def _context(hits: list[Hit]) -> str:
    blocks = []
    for hit in hits:
        blocks.append(f"[{citation_id(hit)}] {hit.chunk['text'][:MAX_CONTEXT_CHARS]}")
    return "\n\n".join(blocks)


def answer_llm(question: str, hits: list[Hit], cfg: LLMConfig | None = None) -> Answer:
    """Llama al proveedor. Si falla, no responde o cita fuera del contexto, cae al modo extractivo."""
    cfg = cfg or llm_config()
    if not cfg.enabled or not hits:
        return answer_offline(question, hits)

    system = (
        "Respondes preguntas sobre políticas internas usando solo el contexto dado. "
        "Cada afirmación debe terminar con la cita exacta [documento#seccion] copiada del contexto. "
        "Si el contexto no alcanza, dilo. No inventes documentos ni secciones."
    )
    body = {
        "model": cfg.model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": f"Contexto:\n{_context(hits)}\n\nPregunta: {question}"},
        ],
    }
    request = urllib.request.Request(
        f"{cfg.base_url}/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {cfg.api_key}"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=cfg.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        text = payload["choices"][0]["message"]["content"].strip()
    except Exception:
        return answer_offline(question, hits)

    allowed = {citation_id(h) for h in hits}
    found = CITATION_RE.findall(text)
    if not found or any(f"{doc}#{sec}" not in allowed for doc, sec in found):
        return answer_offline(question, hits)

    citas = []
    for cid in dict.fromkeys(f"{d}#{s}" for d, s in found):
        hit = next(h for h in hits if citation_id(h) == cid)
        citas.append(_citation(hit))
    return Answer(respuesta=text, citas=citas, modo="llm")


def answer(question: str, hits: list[Hit], cfg: LLMConfig | None = None) -> Answer:
    return answer_llm(question, hits, cfg)
