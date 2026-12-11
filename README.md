# RAG Eval Lab

Sistema de consulta sobre las políticas internas de una empresa ficticia, Grupo Bahía. Cada respuesta sale con la cita del documento y la sección que la sostiene, y el repositorio incluye un banco de 40 preguntas que mide si el retrieval encuentra el documento correcto y si la respuesta está apoyada en el texto recuperado.

El objetivo no es enseñar una llamada a un modelo, sino demostrar el trabajo que hay alrededor: chunking reproducible, búsqueda híbrida, métricas, ablations y control de citas inventadas. Todo corre sin conexión y sin claves de API.

## El problema

Una política interna de 400 palabras no se responde bien con un buscador de palabras clave ni con un modelo suelto. Hacen falta tres cosas:

1. Recuperar el fragmento correcto, no el documento entero.
2. Responder solo con lo que está en ese fragmento.
3. Poder demostrar con números si lo anterior funciona.

Ese es el alcance del proyecto. El corpus son 19 documentos markdown con secciones y cláusulas numeradas: RRHH, seguridad, compras y soporte. El banco de evaluación tiene 40 pares pregunta → documento y fragmento esperado.

## Tres comandos

```bash
make install
make index
make eval
```

El tercero imprime la tabla de métricas y escribe `results.json`. Para consultar por HTTP o abrir el panel:

```bash
make serve      # http://localhost:8123/docs
make dashboard  # Streamlit
```

`make index` crea el índice en `data/index/` y es obligatorio antes de `serve` o `dashboard`.

## Arquitectura

```mermaid
flowchart LR
    A[data/corpus<br/>19 markdown] --> B[rag/ingest.py<br/>chunking 85/20]
    B --> C[(data/index<br/>chunks.json + tfidf.pkl)]
    C --> D[BM25 propio]
    C --> E[TF-IDF sklearn]
    D --> F[RRF k=60]
    E --> F
    F --> G[rag/generate.py<br/>extractivo o proveedor]
    G --> H[FastAPI /ask]
    G --> I[Streamlit]
    J[data/eval/preguntas.jsonl<br/>40 pares] --> K[eval/run_eval.py]
    K --> G
    K --> L[results.json]
    L --> I
```

## Resultados de la evaluación

Corrida real con el modo extractivo, `k=5`, 158 chunks de 19 documentos:

| Métrica | Valor | Qué mide |
|---|---:|---|
| Recall@3 | 0.975 | el documento esperado aparece en los 3 primeros |
| Recall@5 | 1.000 | el documento esperado aparece en los 5 primeros |
| MRR | 0.913 | posición media del primer acierto |
| Precisión de citas | 0.825 | citas que apuntan a la sección esperada |
| Groundedness | 0.910 | tokens de la respuesta presentes en el contexto |
| Tasa sin soporte | 0.000 | respuestas con soporte menor al 60 por ciento |

Ablation del retrieval, mismas 40 preguntas:

| Modo | R@3 | R@5 | MRR |
|---|---:|---:|---:|
| BM25 | 0.975 | 1.000 | 0.913 |
| TF-IDF | 0.975 | 1.000 | 0.926 |
| Híbrido (RRF) | 0.975 | 1.000 | 0.913 |

El híbrido no gana en este corpus. Con 19 documentos de vocabulario muy separado, TF-IDF solo acierta el primero en más casos. RRF iguala a BM25 y queda una centésima por debajo de TF-IDF en MRR. Lo dejo así porque el objetivo del repositorio es medir, no maquillar: la fusión aporta robustez cuando los rankings discrepan, y aquí discrepan poco.

## Cómo funciona

### Corpus e ingesta

Cada documento empieza con título y metadatos, y sigue con secciones `## 1. …`, `## 2. …`. Las cláusulas van numeradas (`2.1`, `2.2`) porque así se citan en la empresa y así se pueden señalar en la respuesta.

`rag/chunking.py` corta por encabezado y aplica una ventana de 85 palabras con solape de 20 dentro de cada sección. El texto del chunk conserva los saltos de línea originales, de modo que una cláusula nunca queda partida a la mitad. El ID es `documento#seccion~n`: mismo corpus, mismos IDs, mismo orden. El índice se guarda en `data/index/chunks.json` y el vectorizador TF-IDF en `data/index/tfidf.pkl`.

### Retrieval

- BM25 propio, 42 líneas, sin dependencias (`rag/bm25.py`). `k1=1.5`, `b=0.75`.
- TF-IDF de scikit-learn con el mismo tokenizador que BM25: minúsculas, sin acentos, sin stopwords.
- Fusión Reciprocal Rank Fusion con `k=60` (`rag/fusion.py`). RRF evita normalizar puntuaciones que no son comparables.

Los modos `bm25` y `tfidf` existen para la ablation y para diagnosticar consultas concretas.

### Generación

Sin clave de API, `rag/generate.py` compone la respuesta con la cláusula literal del chunk mejor rankeado y le añade `[documento#seccion]`. No reescribe, no parafrasea y no puede citar algo que no esté en el retrieval.

Con un proveedor OpenAI-compatible configurado en `.env`, se envía el contexto etiquetado y se exige una cita por afirmación. Antes de devolver la respuesta se comprueban todas las citas contra los chunks recuperados. Si el modelo cita algo que no existe, la respuesta se descarta y se usa el modo extractivo. El modo figura en la respuesta (`extractivo` o `llm`).

### Evaluación

`eval/run_eval.py` recorre las 40 preguntas, recupera, genera y calcula:

- Recall@3 y Recall@5 por documento.
- MRR del documento esperado.
- Precisión de citas: proporción de citas que coinciden con la sección esperada.
- Groundedness: proporción de tokens de contenido de la respuesta que aparecen en el contexto recuperado. Las marcas de cita se excluyen del cálculo.
- Tasa sin soporte: preguntas cuya groundedness queda por debajo de 0.6.

## API

```bash
curl -s -X POST http://localhost:8123/ask \
  -H 'Content-Type: application/json' \
  -d '{"pregunta":"¿Cuántos días de vacaciones se acumulan por mes trabajado?","k":5}'
```

Respuesta real en esta máquina (Raspberry Pi 5):

```json
{
  "respuesta": "Según la documentación: 2.2 El devengo es mensual: 2,5 días por mes trabajado. [rrhh-vacaciones#2-derecho-y-devengo-de-vacaciones]",
  "citas": [
    {
      "doc": "rrhh-vacaciones",
      "seccion": "2-derecho-y-devengo-de-vacaciones",
      "titulo": "2. Derecho y devengo de vacaciones",
      "chunk_id": "rrhh-vacaciones#2-derecho-y-devengo-de-vacaciones~0",
      "score": 0.032787
    }
  ],
  "latencia_ms": 40.04,
  "modo": "extractivo"
}
```

`GET /health` devuelve el estado y el número de chunks. `GET /docs` abre Swagger.

## Decisiones técnicas

- **Chunking por encabezado, no por tamaño fijo.** Las políticas ya están divididas por materia. Cortar cada 500 caracteres parte cláusulas y empeora la cita.
- **Ventana de 85 palabras con 20 de solape.** Es el tamaño que cabe en una sección típica y el que permite citar una cláusula concreta. Un chunk más grande recupera bien pero cita mal.
- **BM25 escrito a mano.** Son 42 líneas, se puede auditar y no ata el proyecto a una librería de búsqueda. La alternativa (rank_bm25) no aportaba nada aquí.
- **TF-IDF en vez de embeddings neuronales.** El corpus es pequeño y el vocabulario, específico. TF-IDF corre en CPU, no descarga modelos y hace el proyecto reproducible en cualquier máquina. Un modelo de embeddings habría que versionarlo y el índice pesaría cientos de megas.
- **RRF sin pesos.** No hay que calibrar la escala de BM25 contra la de coseno. Si un modo falla, el otro sostiene el resultado.
- **Modo extractivo por defecto.** La evaluación tiene que dar el mismo número en cualquier máquina. Depender de un modelo externo haría que las métricas cambiaran sin tocar el código.
- **Citas verificadas también con LLM.** El modelo puede alucinar; el filtro contra los IDs recuperados no.
- **Una cita por respuesta en modo extractivo.** Prefiero una cita correcta a tres citas de secciones vecinas. La precisión de citas lo refleja.
- **`results.json` versionado.** Es la evidencia de la corrida y lo que lee el panel de métricas.

## Limitaciones

- **El retrieval es léxico.** Una pregunta vaga como «¿qué pasa si pierdo el portátil?» devuelve `compras-proveedores` porque comparte la palabra «pasa», aunque el documento correcto sea `seg-uso-aceptable`. No hay expansión de consulta ni reranker semántico. Las 40 preguntas del banco están redactadas con vocabulario cercano al corpus, así que los números no miden paráfrasis libres.
- **Groundedness por solape de tokens es una aproximación.** Detecta texto que no está en el contexto, no detecta una afirmación que usa palabras del contexto con el sentido invertido. Un NLI pequeño sería el siguiente paso.
- **El banco lo escribí yo junto con el corpus.** No es una anotación independiente y puede estar sesgado hacia las palabras que usé en los documentos. Con 40 preguntas, un fallo mueve el recall 2,5 puntos.
- **Precisión de citas 0.825.** En 7 de 40 preguntas el chunk mejor rankeado es otra sección del documento correcto. La respuesta sigue apoyada, pero la cita no es la sección exacta que anoté.
- **Las respuestas extractivas copian una cláusula.** En preguntas con umbrales numéricos («¿quién aprueba una compra de 30.000 dólares?») puede citar la sección correcta y la cláusula vecina. No hay razonamiento aritmético sobre los umbrales.
- **El índice TF-IDF usa pickle.** Está atado a la versión de scikit-learn con la que se generó. `requirements.txt` fija versiones; si se actualiza, hay que reindexar.
- **Sin autenticación, sin concurrencia y sin persistencia de consultas.** Es una demo de evaluación, no un servicio listo para producción.

## Estructura

```
rag-eval-lab/
├── app/
│   ├── api.py              # FastAPI: /ask, /health
│   └── dashboard.py        # Streamlit: consulta + métricas
├── data/
│   ├── corpus/             # 19 políticas markdown
│   ├── eval/preguntas.jsonl
│   └── index/              # generado por make index
├── eval/run_eval.py
├── rag/
│   ├── bm25.py
│   ├── chunking.py
│   ├── config.py
│   ├── fusion.py           # TF-IDF + RRF
│   ├── generate.py
│   ├── ingest.py
│   ├── metrics.py
│   ├── retrieve.py
│   └── text.py
├── tests/                  # 32 tests
├── Makefile
├── requirements.txt
└── results.json
```

## Tests

```bash
make test
```

32 tests con pytest. Cubren:

- El chunking no pierde texto y respeta el tamaño de ventana.
- Los IDs son estables entre ejecuciones y únicos.
- BM25 ordena bien un corpus de control y no puntúa términos desconocidos.
- RRF combina dos rankings y premia los documentos presentes en ambos.
- El modo offline solo cita chunks recuperados y no inventa nada sin contexto.
- La respuesta extractiva es texto literal del chunk.
- La API responde con `TestClient`, valida `k` y expone `/docs`.
- El índice se guarda y se vuelve a cargar.
- El banco tiene 40 pares y cada evidencia existe en el corpus.

## Configurar un proveedor

```bash
cp .env.example .env
# editar OPENAI_BASE_URL, OPENAI_API_KEY y MODEL
```

El modo se activa solo si hay clave y modelo. `make eval` sigue usando el modo extractivo salvo que se ejecute `python -m eval.run_eval --llm`.

## Autor

Jose Reimondez — GB Automations (Panamá).
