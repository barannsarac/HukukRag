"""PDF tablolarını hücre hücre okur ve her satırı tek başına anlaşılır bir cümleye çevirir.

    Mazeretsiz olarak işe geç gelmek: 1. kez: İhtar; 2. kez: 1 (bir) Günlük Ücret Kesintisi; ...
"""

import re
from dataclasses import dataclass, field

import pymupdf

# Tablo satırlarının başına konan görünmez işaret. Chunker satırı bununla tanır, sonra siler.
ROW_MARK = "\ue000"

MIN_LINES = 4  # Sayfada bu kadar çizgi yoksa tablo aranmaz (arama yavaştır)
MAX_WORDS_BETWEEN = 15  # Sayfa numarası ve üst başlık, bölünmüş tabloyu ayırmaz

Rect = tuple[float, float, float, float]


@dataclass
class RenderedTable:
    bbox: Rect
    rows: list[tuple[float, str]] = field(default_factory=list)  # (satırın y konumu, metin)


@dataclass
class _State:
    """Sonraki sayfada devam eden tablo için hatırlananlar."""

    page: int
    bbox: Rect
    header_rows: list[list[str]]
    headers: list[str]
    group: str
    is_last_on_page: bool


def read_tables(document: pymupdf.Document) -> dict[int, list[RenderedTable]]:
    """Sayfa sırasına (0'dan başlar) göre tablolar."""
    result: dict[int, list[RenderedTable]] = {}
    previous: _State | None = None
    for page in document:
        if sum(len(drawing["items"]) for drawing in page.get_cdrawings()) < MIN_LINES:
            continue
        found = [
            table for table in page.find_tables().tables if table.row_count >= 2 and table.col_count >= 2
        ]
        for table in sorted(found, key=lambda t: t.bbox[1]):
            rendered, previous = _render(page, table, previous)
            result.setdefault(page.number, []).append(rendered)
    return result


def _render(page: pymupdf.Page, table, previous: _State | None) -> tuple[RenderedTable, _State]:
    # None: birleştirilmiş hücrenin devamı, "": boş hücre
    raw_rows = table.extract()
    rows = [[None if cell is None else _clean(cell) for cell in row] for row in raw_rows]
    tops = [row.bbox[1] for row in table.rows]

    group = ""
    if previous and _continues(page, table, previous):
        header_rows, headers, group = previous.header_rows, previous.headers, previous.group
        # Başlık yeni sayfada tekrarlandıysa atla
        first = len(header_rows) if rows[: len(header_rows)] == header_rows else 0
    else:
        first = 2 if len(rows) > 2 and None in rows[0] and rows[1][0] is None else 1
        header_rows = rows[:first]
        headers = _column_headers(header_rows)

    rendered = RenderedTable(tuple(table.bbox))
    if len(rows) - first == 1 and (split := _split_single_row(raw_rows[first])):
        rows[first:], tops[first:] = split, [tops[first] + i for i in range(len(split))]

    for index in range(first, len(rows)):
        row = rows[index]
        if _is_full_width(row):
            # Altındaki satırların ortak açıklaması; altında satır yoksa kendi başına bir hüküm
            group = row[0]
            has_children = index + 1 < len(rows) and not _is_full_width(rows[index + 1])
            if has_children:
                continue
            text, group = group, ""
        else:
            if row[0] is None and index > first and not _is_full_width(rows[index - 1]):
                row[0] = rows[index - 1][0]  # Dikey birleştirilmiş hücre alttaki satırlar için de geçerli
            text = _row_text(headers, row, group)
        if text:
            rendered.rows.append((tops[index], ROW_MARK + text))

    below = _count_words(page, table.bbox[3], page.rect.y1)
    state = _State(page.number, rendered.bbox, header_rows, headers, group, below <= MAX_WORDS_BETWEEN)
    return rendered, state


def _continues(page: pymupdf.Page, table, previous: _State) -> bool:
    """Tablo önceki sayfadakinin devamı mı? Aynı sütunlar, araya metin girmemiş."""
    tolerance = (previous.bbox[2] - previous.bbox[0]) * 0.05
    return (
        previous.is_last_on_page
        and page.number == previous.page + 1
        and table.col_count == len(previous.headers)
        and abs(table.bbox[0] - previous.bbox[0]) < tolerance
        and abs(table.bbox[2] - previous.bbox[2]) < tolerance
        and _count_words(page, page.rect.y0, table.bbox[1]) <= MAX_WORDS_BETWEEN
    )


def _count_words(page: pymupdf.Page, top: float, bottom: float) -> int:
    return sum(top <= (word[1] + word[3]) / 2 <= bottom for word in page.get_text("words"))


def _clean(cell: str) -> str:
    return re.sub(r"\s+", " ", cell).strip()


def _column_headers(header_rows: list[list[str | None]]) -> list[str]:
    parents: list[str] = []
    for cell in header_rows[0]:
        # Birleştirilmiş başlık sağındaki sütunları da kapsar
        parents.append(cell if cell is not None else (parents[-1] if parents else ""))
    if len(header_rows) == 1:
        return parents

    headers = []
    for parent, child in zip(parents, header_rows[1]):
        if child and child.isdigit() and "tekerrür" in parent.lower():
            headers.append(f"{child}. kez")
        else:
            headers.append(child or parent)
    return headers


def _is_full_width(row: list[str | None]) -> bool:
    return bool(row[0]) and all(cell is None for cell in row[1:])


def _row_text(headers: list[str], row: list[str | None], group: str) -> str:
    label = row[0] or ""
    # İlk sütun yalnızca sıra numarasıysa satırın adı sayılmaz
    has_label = bool(headers[0]) and any(c.isalpha() for c in label)
    start = 1 if has_label else 0
    pairs = [
        f"{header}: {cell}" if header else cell
        for header, cell in list(zip(headers, row))[start:]
        if cell and (header or any(c.isalpha() for c in cell))
    ]
    parts = [group, label if has_label else "", "; ".join(pairs)]
    return ": ".join(part for part in parts if part)


def _split_single_row(row: list[str | None]) -> list[list[str]] | None:
    """Çizgisiz satırlar tek hücrede toplanmış olabilir: her hücrede aynı sayıda satır varsa ayır."""
    lines = [[_clean(line) for line in (cell or "").split("\n")] for cell in row]
    if len(lines[0]) < 2 or len({len(cell) for cell in lines}) != 1:
        return None
    return [list(cells) for cells in zip(*lines)]
