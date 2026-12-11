import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api import app, get_retriever

PREGUNTA = "¿Cuántos días de vacaciones se acumulan por mes trabajado?"


@pytest.fixture()
def client(index_dir, monkeypatch):
    monkeypatch.setenv("RAG_INDEX_DIR", str(index_dir))
    get_retriever.cache_clear()
    with TestClient(app) as test_client:
        yield test_client
    get_retriever.cache_clear()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["chunks"] > 100


def test_ask_returns_answer_with_citations(client):
    response = client.post("/ask", json={"pregunta": PREGUNTA, "k": 5})
    assert response.status_code == 200
    body = response.json()
    assert body["respuesta"]
    assert body["citas"]
    assert body["citas"][0]["doc"] == "rrhh-vacaciones"
    assert body["latencia_ms"] >= 0
    assert body["modo"] == "extractivo"


def test_ask_citation_ids_exist_in_index(client, index_dir):
    chunks = json.loads((Path(index_dir) / "chunks.json").read_text(encoding="utf-8"))["chunks"]
    ids = {c["id"] for c in chunks}
    body = client.post("/ask", json={"pregunta": PREGUNTA}).json()
    assert all(cita["chunk_id"] in ids for cita in body["citas"])


def test_ask_rejects_invalid_k(client):
    assert client.post("/ask", json={"pregunta": PREGUNTA, "k": 0}).status_code == 422
    assert client.post("/ask", json={"pregunta": ""}).status_code == 422


def test_openapi_docs_available(client):
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json").json()
    assert "/ask" in schema["paths"]
