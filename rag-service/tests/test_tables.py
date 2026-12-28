import pymupdf
import pytest

from app.config import PROJECT_ROOT
from app.ingest.chunker import chunk_pages
from app.ingest.cleaner import clean_pages
from app.ingest.tables import read_tables
from app.models import ChunkType
from tests.pdfs import read_pdf_once

SHGM_PDF = PROJECT_ROOT / "data" / "raw" / "shgm-2-donem-tis.pdf"
KANUN_PDF = PROJECT_ROOT / "data" / "raw" / "4857-sayılı-iş-kanunu.pdf"


def draw_table(page: pymupdf.Page, rows: list[list[str]], top: float) -> None:
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            rect = pymupdf.Rect(50 + j * 150, top + i * 30, 200 + j * 150, top + 30 + i * 30)
            page.draw_rect(rect)
            page.insert_text((rect.x0 + 5, rect.y0 + 18), text)


def row_texts(document: pymupdf.Document) -> list[str]:
    return [text[1:] for tables in read_tables(document).values() for table in tables for _, text in table.rows]


def test_sonraki_sayfada_devam_eden_tablo_basliklari_korur():
    document = pymupdf.open()
    draw_table(document.new_page(), [["Fiil", "Ceza"], ["Gec gelmek", "Ihtar"]], top=700)
    draw_table(document.new_page(), [["Hirsizlik", "Ihrac"], ["Kavga", "Kesinti"]], top=60)
    assert row_texts(document) == ["Gec gelmek: Ceza: Ihtar", "Hirsizlik: Ceza: Ihrac", "Kavga: Ceza: Kesinti"]


def test_araya_metin_giren_tablo_yeni_tablodur():
    document = pymupdf.open()
    draw_table(document.new_page(), [["Fiil", "Ceza"], ["Gec gelmek", "Ihtar"]], top=700)
    page = document.new_page()
    page.insert_text((50, 60), "Bu tablo oncekinden farkli bir konuyu anlatir ve")
    page.insert_text((50, 80), "bu yuzden kendi basliklarini kullanmasi gerekir cunku araya metin girmistir.")
    draw_table(page, [["Yil", "Izin"], ["Bir yil", "14"]], top=120)
    assert row_texts(document) == ["Gec gelmek: Ceza: Ihtar", "Bir yil: Izin: 14"]


@pytest.mark.skipif(not SHGM_PDF.exists(), reason="PDF data/raw içinde yok")
def test_ceza_cetveli():
    result = chunk_pages(clean_pages(read_pdf_once(SHGM_PDF)))
    rows = [c.content for c in result.chunks if c.chunk_type == ChunkType.TABLO]
    assert len(rows) == 54  # Sayfalara göre 12 + 9 + 10 + 12 + 11
    assert rows[0] == (
        "Mazeretsiz olarak 1 saate kadar işe geç gelmek/ erken ayrılmak: 1. kez: İhtar; "
        "2. kez: 1 (bir) Günlük Ücret Kesintisi; 3. kez: 2 (iki) Günlük Ücret Kesintisi; "
        "4. kez: 4 (dört) Günlük Ücret Kesintisi; 5. kez: 5 (beş) Günlük Ücret Kesintisi; 6. kez: İhraç"
    )
    assert "Hırsızlık veya hırsızlığa teşebbüs etmek: 1. kez: İhraç" in rows
    # Ortak açıklama alttaki her satıra eklenir
    assert sum("aşmaması halinde)" in row for row in rows) == 3
    assert sum("aşması halinde)" in row for row in rows) == 3
    assert all("1. kez:" in row for row in rows[:-1])
    # Çizgisiz küçük tablo düz metin olarak okunur
    assert any("51-200 işçi çalıştırılan işyerinde 6 saat" in c.content for c in result.chunks)


@pytest.mark.skipif(not KANUN_PDF.exists(), reason="PDF data/raw içinde yok")
def test_dikey_birlestirilmis_hucre():
    result = chunk_pages(clean_pages(read_pdf_once(KANUN_PDF)))
    rows = [c.content for c in result.chunks if c.chunk_type == ChunkType.TABLO]
    assert len(rows) == 33
    assert any("6552;" in row and "41, 63;" in row and "1/1/2015" in row for row in rows)
