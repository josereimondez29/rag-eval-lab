"""Panel Streamlit: consulta con citas y lectura de las métricas de evaluación."""

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from rag.generate import answer
from rag.retrieve import Retriever

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results.json"

st.set_page_config(page_title="RAG Eval Lab · Grupo Bahía", page_icon="📄", layout="wide")


@st.cache_resource
def get_retriever() -> Retriever:
    return Retriever()


st.title("Auditoría documental de Grupo Bahía")
st.caption("Preguntas sobre políticas internas. Cada respuesta cita el documento y la sección.")

tab_consulta, tab_metricas = st.tabs(["Consulta", "Métricas"])

with tab_consulta:
    with st.form("consulta"):
        pregunta = st.text_input("Pregunta", value="¿Cuántos días de vacaciones se acumulan por mes?")
        k = st.slider("Fragmentos a recuperar", 3, 10, 5)
        enviada = st.form_submit_button("Preguntar")

    if enviada and pregunta.strip():
        retriever = get_retriever()
        hits = retriever.search(pregunta, k)
        result = answer(pregunta, hits)
        st.markdown(result.respuesta)
        st.caption(f"Modo: {result.modo} · {len(result.citas)} citas")
        for cita in result.citas:
            with st.expander(f"[{cita['doc']}#{cita['seccion']}] {cita['titulo']}"):
                st.write(cita["fragmento"])
                st.caption(f"score RRF: {cita['score']}")

with tab_metricas:
    if not RESULTS.exists():
        st.info("Todavía no hay resultados. Ejecuta `make eval` para generarlos.")
    else:
        data = json.loads(RESULTS.read_text(encoding="utf-8"))
        metrics = data["metrics"]
        cols = st.columns(3)
        cols[0].metric("Recall@3", f"{metrics['recall@3']:.3f}")
        cols[1].metric("Recall@5", f"{metrics['recall@5']:.3f}")
        cols[2].metric("MRR", f"{metrics['mrr']:.3f}")
        cols = st.columns(3)
        cols[0].metric("Precisión de citas", f"{metrics['precision_citas']:.3f}")
        cols[1].metric("Groundedness", f"{metrics['groundedness']:.3f}")
        cols[2].metric("Sin soporte", f"{metrics['tasa_sin_soporte']:.3f}")

        st.subheader("Ablación del retrieval")
        st.dataframe(pd.DataFrame(data["ablation"]).T, use_container_width=True)

        st.subheader("Preguntas falladas")
        failures = data.get("fallos", [])
        if failures:
            st.dataframe(pd.DataFrame(failures), use_container_width=True)
        else:
            st.success("Ninguna pregunta quedó fuera del top 5.")

        st.caption(f"Banco: {data['meta']['preguntas']} preguntas · {data['meta']['chunks']} chunks · {data['meta']['documentos']} documentos")
