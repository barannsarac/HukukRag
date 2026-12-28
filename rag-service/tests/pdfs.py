from functools import lru_cache
from pathlib import Path

from app.ingest.pdf_reader import Page, read_pdf


@lru_cache
def read_pdf_once(path: Path) -> list[Page]:
    """Tablo arama yavaş olduğu için aynı PDF testlerde bir kez okunur."""
    return read_pdf(path)
