"""Tokenización y utilidades de texto compartidas por índice, retrieval y métricas."""

import re
import unicodedata

_WORD = re.compile(r"[a-z0-9]+")

STOPWORDS = frozenset(
    """a al algo algun alguna algunas alguno algunos ante antes aquel aquella
    aquellas aquellos aqui asi aun bajo cada como con contra cual cuales cualquier
    cuando de del desde donde dos el ella ellas ello ellos en entre era eran es esa
    esas ese eso esos esta estaba estan estas este esto estos fue fueron ha han hasta
    hay la las le les lo los mas me mi mis mucho muy nada ni no nos nosotros o os
    otra otras otro otros para pero poco por porque que quien se sea segun ser si
    sido sin sobre solo son su sus tambien tan tanto te tiene tienen todo todos tu
    tus un una unas uno unos usted ustedes y ya yo""".split()
)


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def tokenize(text: str) -> list[str]:
    """Minúsculas, sin acentos, sin stopwords. Números de dos cifras se conservan."""
    return [
        w
        for w in _WORD.findall(strip_accents(text.lower()))
        if len(w) > 1 and w not in STOPWORDS
    ]


def analyzer(text: str) -> list[str]:
    """Analyzer para TfidfVectorizer. Función de módulo para que el vectorizador sea serializable."""
    return tokenize(text)


_SENT_SPLIT = re.compile(r"(?<=[.;!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«\"])")


def sentences(text: str) -> list[str]:
    """Una frase por línea y, dentro de la línea, cortes solo ante mayúscula (no en '2.1')."""
    out = []
    for line in text.splitlines():
        for part in _SENT_SPLIT.split(line.strip()):
            part = part.strip()
            if len(part) > 15:
                out.append(part)
    return out


def content_tokens(text: str) -> list[str]:
    """Tokens sin números de cláusula sueltos, para medir soporte de la respuesta."""
    return [t for t in tokenize(text) if not t.isdigit()]
