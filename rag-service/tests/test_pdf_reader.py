import pymupdf
import pytest

from app.config import PROJECT_ROOT
from app.ingest.cleaner import clean_pages
from app.ingest.pdf_reader import PdfReadError, read_pdf
from tests.pdfs import read_pdf_once

SHGM_PDF = PROJECT_ROOT / "data" / "raw" / "shgm-2-donem-tis.pdf"


def test_metinsiz_pdf_reddedilir(tmp_path):
    path = tmp_path / "bos.pdf"
    with pymupdf.open() as document:
        document.new_page()
        document.save(path)
    with pytest.raises(PdfReadError, match="taranmış"):
        read_pdf(path)


def test_bozuk_dosya_reddedilir(tmp_path):
    path = tmp_path / "bozuk.pdf"
    path.write_bytes(b"bu bir pdf degil")
    with pytest.raises(PdfReadError):
        read_pdf(path)


# PDF'ler git'e girmez; dosya yoksa test atlanır
@pytest.mark.skipif(not SHGM_PDF.exists(), reason="SHGM PDF'i data/raw içinde yok")
def test_shgm_sozlesmesi():
    pages = clean_pages(read_pdf_once(SHGM_PDF))
    text = "\n".join(page.text for page in pages)

    assert len(pages) == 25
    assert pages[0].text.startswith("BİRİNCİ BÖLÜM")
    assert "2. DÖNEM TOPLU İŞ SÖZLEŞMESİ" not in text
    assert "Madde 52: YILLIK ÜCRETLİ İZİN SÜRELERİ" in text
    assert "\ufffd" not in text
    assert not any(page.text.endswith(f"\n{page.number}") for page in pages)
