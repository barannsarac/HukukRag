"""Uzun maddeleri anlam sınırlarından böler."""

import textwrap

from app.ingest.chunk import Chunk, Line, Section
from app.ingest.patterns import CLAUSE
from app.models import ChunkType

# Yaklaşık 500 token. En iyi 5 sonuç modele birlikte sığsın diye bu civarda tutuluyor.
MAX_CHARS = 1500

# Ortalama satırı bundan uzun tablolarda her satır ayrı chunk olur
MIN_ROW_CHARS = 100


def sections_to_chunks(sections: list[Section], overlap_lines: int = 0) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section in sections:
        parts = (
            _split_table(section.lines)
            if section.chunk_type == ChunkType.TABLO
            else split_lines(section.lines, overlap_lines)
        )
        for part_no, part in enumerate(parts, start=1):
            chunks.append(
                Chunk(
                    sira=len(chunks),
                    chunk_type=section.chunk_type,
                    madde_no=section.no,
                    madde_baslik=section.title,
                    bolum=section.bolum,
                    parca_no=part_no,
                    sayfa=part[0].page,
                    content="\n".join(line.text for line in part),
                )
            )
    return chunks


def _split_table(lines: list[Line]) -> list[list[Line]]:
    """Ceza cetveli gibi tablolarda her satır kendi başına bir hükümdür; kısa satırlar birleştirilir."""
    rows = [line for line in lines if line.is_table_row]
    if not rows or sum(len(row.text) for row in rows) < MIN_ROW_CHARS * len(rows):
        return split_lines(lines)

    parts: list[list[Line]] = []
    others: list[Line] = []
    for line in lines:
        if line.is_table_row:
            parts += split_lines(others) + split_lines([line])
            others = []
        else:
            others.append(line)
    return parts + split_lines(others)


def split_lines(lines: list[Line], overlap_lines: int = 0) -> list[list[Line]]:
    lines = [
        Line(text, line.page, line.is_table_row)
        for line in lines
        for text in (textwrap.wrap(line.text, MAX_CHARS) if len(line.text) > MAX_CHARS else [line.text])
    ]
    parts: list[list[Line]] = []
    start = 0
    while start < len(lines):
        end = _fit(lines, start)
        if end < len(lines):
            end = _best_break(lines, start, end)
        parts.append(lines[start:end])
        if end >= len(lines):
            break
        # Örtüşme: önceki parçanın son satırları tekrarlanır (en az bir satır ilerleyerek)
        start = max(end - overlap_lines, start + 1)
    return parts


def _fit(lines: list[Line], start: int) -> int:
    size = 0
    for i in range(start, len(lines)):
        size += len(lines[i].text) + (i > start)
        if size > MAX_CHARS:
            return i
    return len(lines)


def _best_break(lines: list[Line], start: int, end: int) -> int:
    """Sığan son yerden geriye doğru: önce fıkra başı, sonra cümle sonu. Parça çok küçülmesin."""
    lowest = start + max(1, (end - start) // 3)
    for i in range(end, lowest - 1, -1):
        if CLAUSE.match(lines[i].text):
            return i
    for i in range(end, lowest - 1, -1):
        if lines[i - 1].text.endswith((".", ";", ":")):
            return i
    return end
