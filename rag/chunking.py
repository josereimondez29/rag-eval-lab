"""Chunking por encabezado markdown + ventana deslizante con solape."""

from dataclasses import asdict, dataclass
import re

from rag.text import strip_accents

WINDOW_WORDS = 85
OVERLAP_WORDS = 20
MIN_TAIL_WORDS = 20


@dataclass
class Chunk:
    id: str
    doc_id: str
    doc_title: str
    section: str
    section_title: str
    text: str
    order: int

    def to_dict(self) -> dict:
        return asdict(self)


def slugify(text: str) -> str:
    out = []
    for ch in strip_accents(text.lower()):
        if ch.isalnum():
            out.append(ch)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-")


def split_sections(markdown: str) -> tuple[str, list[tuple[str, str]]]:
    """Devuelve (título, [(encabezado, cuerpo)]). El texto previo al primer ## va a Introducción."""
    lines = markdown.splitlines()
    title = ""
    sections: list[tuple[str, list[str]]] = []
    current: tuple[str, list[str]] = ("Introducción", [])

    for line in lines:
        if line.startswith("# ") and not title:
            title = line[2:].strip()
        elif line.startswith("## "):
            if any(l.strip() for l in current[1]) or current[0] != "Introducción":
                sections.append((current[0], current[1]))
            current = (line[3:].strip(), [])
        else:
            current[1].append(line)

    if any(l.strip() for l in current[1]):
        sections.append((current[0], current[1]))

    return title, [(h, "\n".join(body).strip()) for h, body in sections]


def _windows(items: list, size: int = WINDOW_WORDS, overlap: int = OVERLAP_WORDS) -> list[list]:
    if len(items) <= size:
        return [items]
    step = size - overlap
    out = [items[i : i + size] for i in range(0, len(items), step)]
    if len(out) > 1 and len(out[-1]) < MIN_TAIL_WORDS:
        out[-2].extend(out.pop())
    return out


def chunk_document(doc_id: str, markdown: str) -> list[Chunk]:
    """Genera chunks deterministas: mismo texto de entrada, mismos IDs y mismo orden."""
    title, sections = split_sections(markdown)
    chunks: list[Chunk] = []
    order = 0

    for heading, body in sections:
        section = slugify(heading)
        if not section:
            continue
        spans = [(m.start(), m.end()) for m in re.finditer(r"\S+", body)]
        if not spans:
            continue
        for i, window in enumerate(_windows(spans)):
            text = body[window[0][0] : window[-1][1]]
            chunks.append(
                Chunk(
                    id=f"{doc_id}#{section}~{i}",
                    doc_id=doc_id,
                    doc_title=title,
                    section=section,
                    section_title=heading,
                    text=f"{heading}\n{text}",
                    order=order,
                )
            )
            order += 1

    return chunks
