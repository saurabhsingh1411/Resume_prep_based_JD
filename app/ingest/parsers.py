"""Text extraction from uploaded resume / JD files.

Supports: PDF, DOCX, HTML, and plain text (TXT / MD / anything else).
Runs fully locally — no LLM tokens spent on ingestion.
"""
import io

try:  # modern package name first
    import pymupdf as fitz
except ImportError:  # pragma: no cover - older alias
    import fitz  # type: ignore

from bs4 import BeautifulSoup
from docx import Document


def extract_text(data: bytes, filename: str = "") -> str:
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        return _pdf(data)
    if name.endswith(".docx"):
        return _docx(data)
    if name.endswith((".html", ".htm")):
        return _html(data)
    # TXT, MD, and unknown types are treated as UTF-8 text.
    return data.decode("utf-8", errors="ignore")


def _pdf(data: bytes) -> str:
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        return "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()


def _docx(data: bytes) -> str:
    document = Document(io.BytesIO(data))
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _html(data: bytes) -> str:
    soup = BeautifulSoup(data, "html.parser")
    return soup.get_text(separator="\n")
