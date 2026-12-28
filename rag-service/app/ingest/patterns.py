"""Chunklama yöntemlerinin ortak metin kuralları."""

import re

# Fıkra ve bent başlangıcı: "A-", "a)", "1.", "(2)", "5.1.", "•"
CLAUSE = re.compile(
    r"^(?:[A-Za-zÇĞİÖŞÜçğıöşü]\s?[)\-–.](?!\w\.)|\(\s?(?:\d{1,2}|[a-zçğıöşü])\s?\)|\d{1,2}[.)\-](?!\d)|\d+(?:\.\d+)+\.?\s|[-•–]\s)"
)

_ORDINAL = (
    "birinci|ikinci|üçüncü|dördüncü|beşinci|altıncı|yedinci|sekizinci|dokuzuncu|onuncu"
    r"|on\s?\w+inci|on\s?\w+ıncı|on\s?\w+üncü|on\s?\w+uncu"
)
_BOLUM = re.compile(
    rf"^(?:(?:{_ORDINAL}|\d+\.|[ivx]+\.?)\s+(?:bölüm|kısım)|(?:bölüm|kısım)\s+(?:\d+|[ivx]+))\s*(?:[:\-–]\s*.+)?$"
)


def lower_tr(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower()


def is_upper(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= 3 and sum(c.isupper() for c in letters) >= 0.8 * len(letters)


def is_bolum(text: str) -> bool:
    """ "BİRİNCİ BÖLÜM", "Bölüm 2: Ücretler" gibi başlıklar. """
    # Roma rakamı I küçültülünce "ı" olur; deseni bozmasın
    return len(text) <= 80 and bool(_BOLUM.match(re.sub(r"\b[ıi]+\b", lambda m: "i" * len(m[0]), lower_tr(text))))


def looks_like_title(text: str, max_length: int = 100) -> bool:
    """Kısa, büyük harfle başlayan ve cümle gibi bitmeyen satır."""
    return (
        3 <= len(text) <= max_length
        and text[0].isupper()
        and text[-1] not in ".,;:"
        and not CLAUSE.match(text)
    )
