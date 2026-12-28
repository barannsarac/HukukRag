"""Belgenin formatını tanır ve uygun yöntemle chunk'lara böler."""

from dataclasses import dataclass

from app.ingest import madde_chunker, numbered_chunker
from app.ingest.chunk import Chunk, DocumentFormat, Line, Section
from app.ingest.pdf_reader import Page
from app.ingest.splitter import sections_to_chunks
from app.ingest.tables import ROW_MARK
from app.models import ChunkType

MIN_HEADINGS = 3  # Bundan az başlık varsa o yapı belgede yok sayılır
PARAGRAPH_OVERLAP_LINES = 2


@dataclass(frozen=True)
class ChunkResult:
    format: DocumentFormat
    chunks: list[Chunk]


def chunk_pages(pages: list[Page]) -> ChunkResult:
    lines = [
        Line(text.removeprefix(ROW_MARK), page.number, text.startswith(ROW_MARK))
        for page in pages
        for text in page.text.split("\n")
        if text
    ]
    if not lines:
        return ChunkResult(DocumentFormat.PARAGRAF, [])

    madde_headings = madde_chunker.find_headings(lines)
    if len(madde_headings) >= MIN_HEADINGS:
        sections = madde_chunker.split_sections(lines, madde_headings)
        return ChunkResult(DocumentFormat.MADDE, sections_to_chunks(sections))

    numbered_headings = numbered_chunker.find_headings(lines)
    if len(numbered_headings) >= MIN_HEADINGS:
        sections = numbered_chunker.split_sections(lines, numbered_headings)
        return ChunkResult(DocumentFormat.NUMARALI, sections_to_chunks(sections))

    # Yapı yok: parçalar biraz örtüşür ki sınıra denk gelen bilgi kaybolmasın
    section = Section(ChunkType.METIN, None, "", "", lines[0].page, lines)
    return ChunkResult(DocumentFormat.PARAGRAF, sections_to_chunks([section], PARAGRAPH_OVERLAP_LINES))
