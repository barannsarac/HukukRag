"""PDF'ten sayfa sayfa ham metin çıkarır."""

from dataclasses import dataclass
from pathlib import Path

import pymupdf

from app.ingest.layout import body_font_size, page_text
from app.ingest.tables import read_tables

# Sayfa başına ortalama bundan az karakter varsa PDF büyük ihtimalle taranmıştır
MIN_AVERAGE_CHARS = 50


class PdfReadError(Exception):
    """PDF okunamadı. Mesaj kullanıcıya gösterilebilir."""


@dataclass(frozen=True)
class Page:
    number: int  # 1'den başlar
    text: str


def read_pdf(path: str | Path) -> list[Page]:
    try:
        with pymupdf.open(path) as document:
            if document.needs_pass:
                raise PdfReadError("PDF şifre korumalı")
            body_size = body_font_size(document)
            tables = read_tables(document)
            pages = [
                Page(number, page_text(page, body_size, tables.get(page.number, [])))
                for number, page in enumerate(document, start=1)
            ]
    except (pymupdf.FileDataError, pymupdf.EmptyFileError) as error:
        raise PdfReadError("PDF dosyası bozuk veya boş") from error

    char_count = sum(len(page.text.strip()) for page in pages)
    if char_count < MIN_AVERAGE_CHARS * len(pages):
        raise PdfReadError("PDF'te yeterli metin yok; taranmış olabilir (OCR gerekir)")
    return pages
