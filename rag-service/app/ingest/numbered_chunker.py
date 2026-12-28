"""Numaralı başlıklardan oluşan sözleşmeler: "5. ÖDEME KOŞULLARI", altında "5.1.", "5.2."."""

import re
from dataclasses import dataclass

from app.ingest.chunk import Line, Section
from app.ingest.patterns import CLAUSE, is_upper, looks_like_title
from app.models import ChunkType

_HEADING = re.compile(r"^(?P<no>\d{1,3})\s*[.)\-–]\s*(?P<baslik>[^\W\d].*)$")


@dataclass(frozen=True)
class Heading:
    index: int
    title: str


def find_headings(lines: list[Line]) -> list[Heading]:
    """Sırayla ilerleyen (1, 2, 3...) ana başlıklar. Büyük harfli başlıklar varsa yalnızca onlar."""
    upper = _sequence(lines, is_upper)
    return upper if len(upper) >= 3 else _sequence(lines, looks_like_title)


def split_sections(lines: list[Line], headings: list[Heading]) -> list[Section]:
    sections: list[Section] = []
    current = Section(ChunkType.METIN, None, "Giriş", "", lines[0].page)
    by_index = {heading.index: heading for heading in headings}
    skip_until = -1

    for index, line in enumerate(lines):
        if index in by_index:
            sections.append(current)
            title = by_index[index].title
            # Alt satıra taşan büyük harfli başlık
            skip_until = index
            if is_upper(title):
                while (
                    skip_until + 1 < len(lines)
                    and is_upper(lines[skip_until + 1].text)
                    and not CLAUSE.match(lines[skip_until + 1].text)
                ):
                    skip_until += 1
                    title += " " + lines[skip_until].text
            current = Section(ChunkType.METIN, None, title, "", line.page)
        elif index > skip_until:
            current.lines.append(line)
    sections.append(current)
    return [section for section in sections if section.lines]


def _sequence(lines: list[Line], is_title) -> list[Heading]:
    headings: list[Heading] = []
    for index, line in enumerate(lines):
        match = _HEADING.match(line.text)
        if match and not line.is_table_row and int(match["no"]) == len(headings) + 1 and is_title(match["baslik"]):
            headings.append(Heading(index, line.text))
    return headings
