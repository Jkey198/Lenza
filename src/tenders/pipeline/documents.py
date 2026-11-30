"""Text extraction from documentation files into source-addressable chunks."""

import logging
import re
from dataclasses import dataclass
from pathlib import Path

from tenders.models import DocumentRef

log = logging.getLogger(__name__)

MAX_CHUNK_CHARS = 2000
INTRO_SECTION = "Начало документа"
# "1. Общие положения", "3.2 Требования" — short numbered lines without a trailing period
_NUMBERED_HEADING = re.compile(r"^\d+(\.\d+)*\.?\s+\S.{0,100}$")


@dataclass(frozen=True)
class DocChunk:
    file: str
    section: str
    text: str


class UnsafeDocumentPath(ValueError):
    pass


def resolve_document(doc: DocumentRef, root: Path) -> Path:
    """Map a document reference to a local file that must stay inside `root`."""
    if not doc.path:
        raise FileNotFoundError(f"document {doc.name} has no local copy")
    base = root.resolve()
    path = (base / doc.path).resolve()
    if not path.is_relative_to(base):
        raise UnsafeDocumentPath(doc.path)
    return path


def extract_chunks(path: Path, display_name: str | None = None) -> list[DocChunk]:
    name = display_name or path.name
    suffix = path.suffix.lower()
    if suffix in {".md", ".txt"}:
        sections = _text_sections(path.read_text(encoding="utf-8"))
    elif suffix == ".pdf":
        sections = _pdf_sections(path)
    elif suffix == ".docx":
        sections = _docx_sections(path)
    elif suffix == ".xlsx":
        sections = _xlsx_sections(path)
    else:
        log.warning("unsupported document type: %s", path)
        return []
    chunks: list[DocChunk] = []
    for section, text in sections:
        text = text.strip()
        if not text:
            continue
        parts = _split_long(text)
        for index, part in enumerate(parts, start=1):
            label = section if len(parts) == 1 else f"{section} (часть {index})"
            chunks.append(DocChunk(file=name, section=label, text=part))
    return chunks


def extract_tender_chunks(documents: list[DocumentRef], root: Path) -> list[DocChunk]:
    chunks: list[DocChunk] = []
    for doc in documents:
        try:
            chunks.extend(extract_chunks(resolve_document(doc, root), doc.name))
        except (OSError, UnsafeDocumentPath, ValueError) as exc:
            log.warning("cannot read document %s: %s", doc.name, exc)
    return chunks


def _is_heading(line: str) -> str | None:
    stripped = line.strip()
    if stripped.startswith('#'):
        return stripped.lstrip('#').strip() or None
    if _NUMBERED_HEADING.match(stripped) and not stripped.endswith(('.', ';', ',')):
        return stripped
    return None


def _text_sections(text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current, buffer = INTRO_SECTION, []
    for line in text.splitlines():
        heading = _is_heading(line)
        if heading:
            sections.append((current, "\n".join(buffer)))
            current, buffer = heading, []
        else:
            buffer.append(line)
    sections.append((current, "\n".join(buffer)))
    return sections


def _pdf_sections(path: Path) -> list[tuple[str, str]]:
    from pypdf import PdfReader

    reader = PdfReader(path)
    return [(f"стр. {i}", page.extract_text() or "") for i, page in enumerate(reader.pages, 1)]


def _docx_sections(path: Path) -> list[tuple[str, str]]:
    import docx

    document = docx.Document(str(path))
    sections: list[tuple[str, str]] = []
    current, buffer = INTRO_SECTION, []
    for paragraph in document.paragraphs:
        style = (paragraph.style.name or "").lower() if paragraph.style else ""
        if style.startswith(("heading", "заголовок")) and paragraph.text.strip():
            sections.append((current, "\n".join(buffer)))
            current, buffer = paragraph.text.strip(), []
        else:
            buffer.append(paragraph.text)
    sections.append((current, "\n".join(buffer)))
    for index, table in enumerate(document.tables, 1):
        rows = [" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows]
        sections.append((f"таблица {index}", "\n".join(rows)))
    return sections


def _xlsx_sections(path: Path) -> list[tuple[str, str]]:
    from openpyxl import load_workbook

    workbook = load_workbook(path, read_only=True, data_only=True)
    sections = []
    for sheet in workbook.worksheets:
        rows = [
            " | ".join("" if cell is None else str(cell) for cell in row)
            for row in sheet.iter_rows(values_only=True)
            if any(cell is not None for cell in row)
        ]
        sections.append((f"лист «{sheet.title}»", "\n".join(rows)))
    workbook.close()
    return sections


def _split_long(text: str) -> list[str]:
    if len(text) <= MAX_CHUNK_CHARS:
        return [text]
    parts, buffer = [], ""
    for paragraph in text.split("\n"):
        if buffer and len(buffer) + len(paragraph) + 1 > MAX_CHUNK_CHARS:
            parts.append(buffer)
            buffer = ""
        buffer = f"{buffer}\n{paragraph}" if buffer else paragraph
    if buffer:
        parts.append(buffer)
    return parts
