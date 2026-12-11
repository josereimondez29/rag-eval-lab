"""API HTTP del sistema RAG."""

from functools import lru_cache
from time import perf_counter

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from rag.generate import answer
from rag.retrieve import Retriever

app = FastAPI(
    title="RAG Eval Lab · Grupo Bahía",
    description="Preguntas sobre políticas internas con citas verificables [documento#seccion].",
    version="1.0.0",
)


class AskRequest(BaseModel):
    pregunta: str = Field(min_length=3, examples=["¿Cuántos días de vacaciones se acumulan al mes?"])
    k: int = Field(default=5, ge=1, le=20)


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    return Retriever()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "chunks": len(get_retriever().chunks)}


@app.post("/ask")
def ask(request: AskRequest) -> dict:
    try:
        retriever = get_retriever()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    started = perf_counter()
    hits = retriever.search(request.pregunta, request.k)
    result = answer(request.pregunta, hits)
    latency_ms = round((perf_counter() - started) * 1000, 2)

    return {
        "respuesta": result.respuesta,
        "citas": [
            {
                "doc": c["doc"],
                "seccion": c["seccion"],
                "titulo": c["titulo"],
                "chunk_id": c["chunk_id"],
                "score": c["score"],
            }
            for c in result.citas
        ],
        "latencia_ms": latency_ms,
        "modo": result.modo,
    }
