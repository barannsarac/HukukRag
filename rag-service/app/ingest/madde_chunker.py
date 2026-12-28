"""Maddelerden oluşan belgeler: TİS, kanun, yönetmelik. Her madde bir bölümdür."""

import re
from dataclasses import dataclass

from app.ingest.chunk import Line, Section
from app.ingest.patterns import CLAUSE, is_bolum, is_upper, looks_like_title
from app.models import ChunkType

_HEADING = re.compile(
    r"^(?:(?P<tur>ge[çc]ici|ek)\s+)?madde\s*(?P<no>\d{1,4})(?P<harf>/[A-ZÇĞİÖŞÜ])?\s*(?P<ayrac>[:.\-–—]+)?\s*(?P<kalan>.*)$",
    re.IGNORECASE,
)
_TABLE = re.compile(r"^EK\s*[:\-–]?\s*\d+\b|\bCETVEL|\bEK\s*[:\-–]?\s*\d+\s*\)|\bGÖSTERİR (?:LİSTE|TABLO)")
_SIGNATURE = re.compile(r"\bTEMSİLCİLERİ\b|^İMZALAR?\b")
MAX_SEQUENCE_GAP = 3


@dataclass
class Heading:
    index: int
    chunk_type: ChunkType
    no: int
    suffix: str
    rest: str
    title: str = ""


def find_headings(lines: list[Line]) -> list[Heading]:
    """Madde başlıklarını bulur; "Madde 41 hükümleri uygulanır" gibi metin içi atıfları eler."""
    headings: list[Heading] = []
    last_no: dict[ChunkType, int] = {}
    for index, line in enumerate(lines):
        match = _HEADING.match(line.text)
        if not match or line.is_table_row:
            continue
        no, separator, rest = int(match["no"]), match["ayrac"] or "", match["kalan"]
        if rest and (rest[0].islower() or rest[0] in "'’,;)"):
            continue

        chunk_type = _chunk_type(match["tur"])
        if not separator or separator == "." or not rest:
            # Ayraç yoksa atıf olabilir: yalnızca numara sırayla ilerliyorsa kabul et
            last = last_no.get(chunk_type, 0)
            if not last < no <= last + MAX_SEQUENCE_GAP:
                continue
        last_no[chunk_type] = no
        headings.append(Heading(index, chunk_type, no, match["harf"] or "", rest))
    return headings


def split_sections(lines: list[Line], headings: list[Heading]) -> list[Section]:
    consumed = _resolve_titles(lines, headings)
    by_index = {heading.index: heading for heading in headings}
    last_heading = headings[-1].index

    sections: list[Section] = []
    current = Section(ChunkType.METIN, None, "Giriş", "", lines[0].page)
    bolum = ""
    skip_index = -1

    for index, line in enumerate(lines):
        if index in by_index:
            heading = by_index[index]
            sections.append(current)
            title = f"({heading.no}{heading.suffix}) {heading.title}".strip() if heading.suffix else heading.title
            current = Section(heading.chunk_type, heading.no, title, bolum, line.page)
            if heading.rest:
                current.lines.append(Line(heading.rest, line.page))
        elif index in consumed or index == skip_index:
            continue
        elif is_bolum(line.text):
            bolum = line.text
            following = index + 1
            if (
                following < len(lines)
                and following not in by_index
                and following not in consumed
                and looks_like_title(lines[following].text)
            ):
                bolum = f"{bolum} - {lines[following].text}"
                skip_index = following
        elif index > last_heading and (table_title := _table_title(lines, index)):
            sections.append(current)
            current = Section(ChunkType.TABLO, None, table_title, "", line.page)
            if table_title != line.text:
                skip_index = index + 1
        elif index > last_heading and current.chunk_type != ChunkType.IMZA and is_upper(line.text) and _SIGNATURE.search(line.text):
            sections.append(current)
            current = Section(ChunkType.IMZA, None, "İmza", "", line.page, [line])
        else:
            current.lines.append(line)
    sections.append(current)

    # Yalnızca başlıktan oluşan maddede ("Mülga" gibi) başlığın kendisi içeriktir
    for section in sections:
        if not section.lines and section.no is not None and section.title:
            section.lines.append(Line(section.title, section.page))
    return [section for section in sections if section.lines]


def _table_title(lines: list[Line], index: int) -> str | None:
    """Belge sonundaki ek tablonun başlığı. Büyük harflidir, iki satıra taşabilir."""
    text = lines[index].text
    if lines[index].is_table_row or not is_upper(text):
        return None
    if _TABLE.search(text):
        return text
    if index + 1 < len(lines) and is_upper(lines[index + 1].text):
        joined = f"{text} {lines[index + 1].text}"
        if _TABLE.search(joined):
            return joined
    return None


def _chunk_type(prefix: str | None) -> ChunkType:
    if not prefix:
        return ChunkType.MADDE
    return ChunkType.EK_MADDE if prefix.lower() == "ek" else ChunkType.GECICI_MADDE


def _resolve_titles(lines: list[Line], headings: list[Heading]) -> set[int]:
    """Madde adlarını belirler. Dönen satırlar başlığa aittir, madde metnine eklenmez."""
    heading_indexes = {heading.index for heading in headings}
    consumed: set[int] = set()

    def text_at(index: int) -> str | None:
        if (
            0 <= index < len(lines)
            and index not in heading_indexes
            and not lines[index].is_table_row
            and not is_bolum(lines[index].text)
        ):
            return lines[index].text
        return None

    def has_inline_title(heading: Heading) -> bool:
        following = text_at(heading.index + 1)
        return is_upper(heading.rest) or (
            looks_like_title(heading.rest, 80) and following is not None and not following[0].islower()
        )

    # "Madde 5: Amaç" yazımı ancak belgenin genelinde kullanılıyorsa kabul edilir; yoksa
    # "Madde 8 - İş sözleşmesi, bir tarafın" gibi cümle başları başlık sanılır
    inline_style = sum(map(has_inline_title, headings)) >= len(headings) / 2

    # 1) Aynı satırda ya da altında: "Madde 5: AMAÇ"
    for heading in headings:
        if heading.rest and not is_upper(heading.rest):
            if inline_style and has_inline_title(heading):
                heading.title, heading.rest = heading.rest, ""
            continue

        parts = [heading.rest] if heading.rest else []
        index = heading.index + 1
        while (text := text_at(index)) and is_upper(text) and not CLAUSE.match(text) and not _TABLE.search(text):
            parts.append(text)
            consumed.add(index)
            index += 1
        heading.title, heading.rest = " ".join(parts), ""

    # 2) Kanunlarda bir üst satırda: "Amaç ve kapsam" / "MADDE 1 – Bu Kanunun..."
    if sum(bool(heading.title) for heading in headings) < len(headings) / 2:
        for heading in headings:
            index = heading.index - 1
            candidate = text_at(index)
            if heading.title or not candidate or index in consumed or not looks_like_title(candidate):
                continue
            before = lines[index - 1].text if index > 0 else ""
            if is_bolum(before):
                continue  # Bölüm adıdır, madde adı değil
            if not before or before[-1] in ".:;)" or index - 1 in heading_indexes or looks_like_title(before):
                heading.title = candidate
                consumed.add(index)
    return consumed
