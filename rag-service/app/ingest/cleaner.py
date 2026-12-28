"""Ham PDF metnini temizler: üst/alt bilgi, sayfa numarası, fazla boşluk, bölünmüş kelime."""

import re
import unicodedata
from collections import Counter

from app.ingest.pdf_reader import Page
from app.ingest.tables import ROW_MARK

EDGE_LINE_COUNT = 3  # Üst/alt bilgi sayfanın ilk veya son 3 satırında aranır
MIN_REPEAT_PAGES = 3

MADDE_PATTERN = re.compile(r"\bmadde\s*\d+", re.IGNORECASE)


def clean_pages(pages: list[Page]) -> list[Page]:
    page_lines = [_split_lines(page.text) for page in pages]
    repeated = _find_repeated_edges(page_lines)

    return [
        Page(page.number, _join_hyphenated("\n".join(_strip_edges(lines, page.number, repeated))))
        for page, lines in zip(pages, page_lines)
    ]


def _split_lines(text: str) -> list[str]:
    # NFC: "u" + "¨" gibi iki parçalı harfleri tek "ü" karakterine çevirir
    text = unicodedata.normalize("NFC", text).replace("\u00ad", "")
    # Formlardaki "Adı:.........." noktalarını kısalt
    text = re.sub(r"[.…_]{4,}", "...", text)
    lines = (re.sub(r"\s+", " ", line).strip() for line in text.splitlines())
    return [line for line in lines if line]


def _edge_key(line: str) -> str | None:
    """Sayfadan sayfaya yalnızca numarası değişen satırlar aynı sayılır: "Sayfa 3" = "Sayfa 4"."""
    if MADDE_PATTERN.search(line) or line.startswith(ROW_MARK):
        return None  # Madde başlıkları ve tablo satırları asla silinmez
    return re.sub(r"\d+", "#", line)


def _edge_indexes(lines: list[str]) -> set[int]:
    count = len(lines)
    return {i for i in range(count) if i < EDGE_LINE_COUNT or i >= count - EDGE_LINE_COUNT}


def _find_repeated_edges(page_lines: list[list[str]]) -> set[str]:
    """Sayfaların en az yarısının kenarında tekrarlanan satırları bulur."""
    counter: Counter[str] = Counter()
    for lines in page_lines:
        keys = {_edge_key(lines[i]) for i in _edge_indexes(lines)}
        counter.update(key for key in keys if key is not None)

    threshold = max(MIN_REPEAT_PAGES, len(page_lines) / 2)
    return {key for key, count in counter.items() if count >= threshold}


def _strip_edges(lines: list[str], page_number: int, repeated: set[str]) -> list[str]:
    edges = _edge_indexes(lines)
    last = len(lines) - 1
    return [
        line
        for i, line in enumerate(lines)
        if not (i in edges and _edge_key(line) in repeated)
        and not (i == last and line == str(page_number))
    ]


def _join_hyphenated(text: str) -> str:
    # "sözleş-\nmesi" -> "sözleşmesi"
    text = re.sub(r"(?<=[a-zçğıöşü])-\n(?=[a-zçğıöşü])", "", text)
    # "HAVA-\nİŞ" -> "HAVA-İŞ": büyük harfte tire kelimenin parçasıdır
    return re.sub(r"(?<=[A-ZÇĞİÖŞÜ])-\n(?=[A-ZÇĞİÖŞÜ])", "-", text)
