import docx
import pytest
from openpyxl import Workbook

from tenders.models import DocumentRef
from tenders.pipeline.documents import (
    INTRO_SECTION,
    UnsafeDocumentPath,
    extract_chunks,
    resolve_document,
)


def test_markdown_sections(tmp_path):
    path = tmp_path / "tz.md"
    path.write_text(
        "Вводный текст.\n# 1. Предмет\nУборка.\n3.2 Требования к участнику\nЛицензия.\n"
    )
    chunks = extract_chunks(path)
    assert [(c.section, c.text) for c in chunks] == [
        (INTRO_SECTION, "Вводный текст."),
        ("1. Предмет", "Уборка."),
        ("3.2 Требования к участнику", "Лицензия."),
    ]


def test_docx_headings_and_tables(tmp_path):
    document = docx.Document()
    document.add_heading("Сроки", level=1)
    document.add_paragraph("Срок оказания услуг: 10 дней.")
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Позиция"
    table.rows[0].cells[1].text = "Количество"
    path = tmp_path / "doc.docx"
    document.save(path)

    chunks = extract_chunks(path, "ТЗ.docx")
    assert chunks[0].file == "ТЗ.docx"
    assert chunks[0].section == "Сроки"
    assert "10 дней" in chunks[0].text
    assert chunks[1].section == "таблица 1"
    assert "Позиция | Количество" in chunks[1].text


def test_xlsx_sheets(tmp_path):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Спецификация"
    sheet.append(["Товар", "Кол-во"])
    sheet.append(["Стол", 60])
    path = tmp_path / "spec.xlsx"
    workbook.save(path)

    chunks = extract_chunks(path)
    assert chunks[0].section == "лист «Спецификация»"
    assert "Стол | 60" in chunks[0].text


def test_long_text_is_split(tmp_path):
    path = tmp_path / "long.txt"
    path.write_text("\n".join("строка " * 30 for _ in range(30)))
    chunks = extract_chunks(path)
    assert len(chunks) > 1
    assert chunks[0].section.endswith("(часть 1)")


def test_path_traversal_is_blocked(tmp_path):
    with pytest.raises(UnsafeDocumentPath):
        resolve_document(DocumentRef(name="x", path="../../etc/passwd"), tmp_path)
