"""Sayfadaki kelimeleri okuma sırasına dizer. İki sütunlu sayfalarda önce sol, sonra sağ sütun okunur.

PyMuPDF'in hazır sıralaması (sort=True) iki sütunun satırlarını birbirine karıştırdığı ve
"fi/fl" bitişik harflerini kaybettiği için kullanılmıyor.
Dipnotlar ve metindeki dipnot numaraları da burada, yazı boyutuna bakılarak ayıklanır.
"""

import re
from collections import Counter
from dataclasses import dataclass

import pymupdf

from app.ingest.tables import RenderedTable

MIN_COLUMN_WIDTH = 0.3  # Sayfa genişliğine oranı; dar bloklar (tablo hücreleri) sütun sayılmaz


@dataclass(frozen=True)
class Word:
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    size: float


@dataclass(frozen=True)
class Block:
    x0: float
    y0: float
    x1: float
    words: list[Word]


def body_font_size(document: pymupdf.Document) -> float:
    """Belgede en çok kullanılan yazı boyutu."""
    sizes: Counter[float] = Counter()
    for page in document:
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    sizes[round(span["size"], 1)] += len(span["text"].strip())
    return sizes.most_common(1)[0][0] if sizes else 0.0


def page_text(page: pymupdf.Page, body_size: float, tables: list[RenderedTable] = ()) -> str:
    blocks = _replace_tables(_read_blocks(page, body_size), tables, body_size)
    blocks = _remove_footnotes(blocks, body_size)
    middle = page.rect.x0 + page.rect.width / 2

    if not _has_two_columns(blocks, middle, page.rect.width):
        return _lines_text([word for block in blocks for word in block.words])

    parts: list[str] = []
    left: list[Word] = []
    right: list[Word] = []
    for block in sorted(blocks, key=lambda b: b.y0):
        if block.x1 <= middle:
            left += block.words
        elif block.x0 >= middle:
            right += block.words
        else:  # Sayfayı boydan boya geçen blok: üstündeki sütunlar bitti
            parts += [_lines_text(left), _lines_text(right), _lines_text(block.words)]
            left, right = [], []
    parts += [_lines_text(left), _lines_text(right)]
    return "\n".join(part for part in parts if part)


def _read_blocks(page: pymupdf.Page, body_size: float) -> list[Block]:
    blocks = []
    for block in page.get_text("rawdict")["blocks"]:
        words = [word for line in block.get("lines", []) for word in _read_words(line, body_size)]
        if words:
            blocks.append(_make_block(words))
    return blocks


def _make_block(words: list[Word]) -> Block:
    return Block(min(w.x0 for w in words), min(w.y0 for w in words), max(w.x1 for w in words), words)


def _read_words(line: dict, body_size: float) -> list[Word]:
    words: list[Word] = []
    chars: list[tuple[dict, float]] = []

    def flush() -> None:
        if chars:
            boxes = [char["bbox"] for char, _ in chars]
            words.append(
                Word(
                    min(b[0] for b in boxes), min(b[1] for b in boxes),
                    max(b[2] for b in boxes), max(b[3] for b in boxes),
                    "".join(char["c"] for char, _ in chars), chars[0][1],
                )
            )
            chars.clear()

    for span in line["spans"]:
        previous = "".join(char["c"] for char, _ in chars)
        if _is_footnote_mark(span, previous, body_size):
            continue
        for char in span["chars"]:
            if char["c"].isspace():
                flush()
            else:
                chars.append((char, span["size"]))
    flush()
    return words


def _replace_tables(blocks: list[Block], tables: list[RenderedTable], body_size: float) -> list[Block]:
    """Tablo alanındaki dağınık kelimelerin yerine hazır satır metinlerini koyar."""
    for table in tables:
        x0, y0, x1, y1 = table.bbox
        outside = [
            [w for w in block.words if not (x0 <= (w.x0 + w.x1) / 2 <= x1 and y0 <= (w.y0 + w.y1) / 2 <= y1)]
            for block in blocks
        ]
        blocks = [_make_block(words) for words in outside if words]
        rows = [Word(x0, top, x1, top + 1, text, body_size) for top, text in table.rows]
        if rows:
            blocks.append(_make_block(rows))
    return blocks


def _is_footnote_mark(span: dict, previous_word: str, body_size: float) -> bool:
    """Kelimenin sağ üstündeki dipnot numarası: "çalışma⁵". "m²" ve "06.⁰⁰" gibi yazımlara dokunmaz."""
    text = "".join(char["c"] for char in span["chars"]).strip()
    is_superscript = bool(span["flags"] & pymupdf.TEXT_FONT_SUPERSCRIPT)
    return (
        is_superscript
        and text.isdigit()
        and span["size"] <= body_size * 0.8
        and not re.fullmatch(r"[\d.,]*(?:m|cm|mm|km|dm)", previous_word.lower())
        and not re.search(r"\d[.,:]?$", previous_word)
    )


def _remove_footnotes(blocks: list[Block], body_size: float) -> list[Block]:
    """Sayfa altındaki dipnotları çıkarır.

    Dipnot, satır başında çok küçük bir numarayla başlar ve altındaki bütün metin
    gövdeden küçük yazıyla basılmıştır.
    """
    words = [word for block in blocks for word in block.words]
    marks = [w for w in words if w.text.isdigit() and w.size <= body_size * 0.7 and _starts_line(w, words)]
    if not marks:
        return blocks

    # Satırın üstü numaraya göre biraz yukarıda olabilir
    top = min(mark.y0 for mark in marks) - body_size * 0.4
    below = [w for w in words if w.y0 >= top]
    small = [w for w in below if w.size < body_size * 0.97]
    if len(small) < len(below) * 0.9:
        return blocks

    kept = [[w for w in block.words if w.y0 < top or w.size >= body_size * 0.97] for block in blocks]
    return [_make_block(words) for words in kept if words]


def _starts_line(word: Word, words: list[Word]) -> bool:
    center = (word.y0 + word.y1) / 2
    return not any(w.x1 <= word.x0 and w.y0 < center < w.y1 for w in words)


def _has_two_columns(blocks: list[Block], middle: float, page_width: float) -> bool:
    wide = [b for b in blocks if b.x1 - b.x0 >= page_width * MIN_COLUMN_WIDTH]
    left = sum(len(b.words) for b in wide if b.x1 <= middle)
    right = sum(len(b.words) for b in wide if b.x0 >= middle)
    total = sum(len(b.words) for b in blocks)
    return min(left, right) >= 20 and left + right >= total * 0.5


def _lines_text(words: list[Word]) -> str:
    """Aynı yükseklikteki kelimeleri tek satırda birleştirir."""
    lines: list[list[Word]] = []
    for word in sorted(words, key=lambda w: (w.y0 + w.y1) / 2):
        center = (word.y0 + word.y1) / 2
        if lines:
            first = lines[-1][0]
            if abs(center - (first.y0 + first.y1) / 2) < (first.y1 - first.y0) * 0.5:
                lines[-1].append(word)
                continue
        lines.append([word])
    return "\n".join(" ".join(w.text for w in sorted(line, key=lambda w: w.x0)) for line in lines)
