import pytest

from app.config import PROJECT_ROOT
from app.ingest.chunk import DocumentFormat
from app.ingest.chunker import chunk_pages
from app.ingest.cleaner import clean_pages
from app.ingest.pdf_reader import Page
from app.ingest.splitter import MAX_CHARS
from app.models import ChunkType
from tests.pdfs import read_pdf_once

RAW = PROJECT_ROOT / "data" / "raw"
SHGM_PDF = RAW / "shgm-2-donem-tis.pdf"
KANUN_PDF = RAW / "4857-sayılı-iş-kanunu.pdf"
BANKA_PDF = RAW / "GENEL_BANKACILIK_SOZLESMESI_J_Serisitesttornek.pdf"


def chunk_text(text: str):
    return chunk_pages([Page(1, text)])


def test_tis_formati():
    result = chunk_text(
        "BİRİNCİ BÖLÜM\nGenel Hükümler\nMadde 1: AMAÇ\nAmaç metni.\nMadde 2: TARAFLAR VE\nTANIMLAR\nA-TARAFLAR\n"
        "Taraf metni.\nMadde 41 hükümleri saklıdır.\nİKİNCİ BÖLÜM\nÜcret\nMadde 3: ÜCRET\nÜcret metni.\n"
        "Geçici Madde 1:\nGeçiş metni.\nCEZA CETVELİ(EK:1)\nGeç gelmek İhtar\nİŞVEREN TEMSİLCİLERİ\nAd Soyad"
    )
    chunks = result.chunks
    assert result.format == DocumentFormat.MADDE
    assert [(c.chunk_type, c.madde_no) for c in chunks] == [
        (ChunkType.MADDE, 1), (ChunkType.MADDE, 2), (ChunkType.MADDE, 3),
        (ChunkType.GECICI_MADDE, 1), (ChunkType.TABLO, None), (ChunkType.IMZA, None),
    ]
    assert chunks[1].madde_baslik == "TARAFLAR VE TANIMLAR"
    assert chunks[1].content == "A-TARAFLAR\nTaraf metni.\nMadde 41 hükümleri saklıdır."
    assert chunks[0].bolum == "BİRİNCİ BÖLÜM - Genel Hükümler"
    assert chunks[2].bolum == "İKİNCİ BÖLÜM - Ücret"


def test_kanun_formati():
    result = chunk_text(
        "BİRİNCİ BÖLÜM\nGenel Hükümler\nAmaç ve kapsam\nMADDE 1 – Bu Kanunun amacı işverenler ile\nişçilerin haklarını düzenlemektir.\n"
        "Tanımlar\nMADDE 2 – Bir iş sözleşmesine dayanarak çalışan\nkişiye işçi denir.\nMADDE 3 – (Mülga)\n"
        "EK MADDE 1 – Ek hüküm metni burada\nyer alır.\nGEÇİCİ MADDE 1 – Geçiş hükmü burada\nyer alır."
    )
    chunks = result.chunks
    assert result.format == DocumentFormat.MADDE
    assert [(c.chunk_type, c.madde_no, c.madde_baslik) for c in chunks] == [
        (ChunkType.MADDE, 1, "Amaç ve kapsam"), (ChunkType.MADDE, 2, "Tanımlar"), (ChunkType.MADDE, 3, ""),
        (ChunkType.EK_MADDE, 1, ""), (ChunkType.GECICI_MADDE, 1, ""),
    ]
    assert chunks[0].content.startswith("Bu Kanunun amacı")
    assert chunks[0].content.endswith("düzenlemektir.")


def test_kanunda_cumle_basi_baslik_sanilmaz():
    result = chunk_text(
        "Amaç\nMADDE 1 – Bu Kanunun amacı işçilerin\nhaklarını düzenlemektir.\nTanım ve şekil\n"
        "MADDE 2 – İş sözleşmesi, bir tarafın iş görmeyi, diğer tarafın\n(işveren) ücret ödemeyi üstlenmesidir.\n"
        "Yürürlük\nMADDE 3 – Bu Kanun yayımı tarihinde\nyürürlüğe girer.\n"
        "KANUNA EK GETİREN MEVZUATIN\nYÜRÜRLÜK TARİHLERİNİ GÖSTERİR LİSTE\n6552 11/9/2014"
    )
    assert [c.madde_baslik for c in result.chunks[:3]] == ["Amaç", "Tanım ve şekil", "Yürürlük"]
    assert result.chunks[1].content.startswith("İş sözleşmesi, bir tarafın")
    assert result.chunks[3].chunk_type == ChunkType.TABLO
    assert result.chunks[3].content == "6552 11/9/2014"


def test_numarali_format():
    result = chunk_text(
        "HİZMET SÖZLEŞMESİ\n1. TARAFLAR\n1.1. Birinci taraf.\n2. SÖZLEŞMENİN KONUSU VE\nKAPSAMI\n2.1. Konu metni.\n"
        "1. listedeki ilk iş;\n2. listedeki ikinci iş;\n3. ÖDEME\nÖdeme metni."
    )
    assert result.format == DocumentFormat.NUMARALI
    assert [c.madde_baslik for c in result.chunks] == [
        "Giriş", "1. TARAFLAR", "2. SÖZLEŞMENİN KONUSU VE KAPSAMI", "3. ÖDEME",
    ]
    assert "listedeki ikinci iş" in result.chunks[2].content


def test_yapisiz_metin_ortusen_parcalara_bolunur():
    lines = [f"Bu {n}. cümle belgenin düz metin kısmında yer alır ve bir başlığı yoktur." for n in range(80)]
    result = chunk_text("\n".join(lines))
    assert result.format == DocumentFormat.PARAGRAF
    assert len(result.chunks) > 2
    assert result.chunks[1].content.split("\n")[0] == result.chunks[0].content.split("\n")[-2]
    assert all(line in "\n".join(c.content for c in result.chunks) for line in lines)


def test_uzun_madde_fikra_basindan_bolunur():
    clauses = [f"{harf}) " + "Fıkra metni burada devam eder. " * 20 for harf in "abcdef"]
    result = chunk_text("Madde 1: A BAŞLIĞI\n" + "\n".join(clauses) + "\nMadde 2: BBB\nx.\nMadde 3: CCC\ny.")
    parts = [c for c in result.chunks if c.madde_no == 1]
    assert len(parts) > 1
    assert all(part.content[1] == ")" for part in parts)
    assert [part.parca_no for part in parts] == list(range(1, len(parts) + 1))
    assert all("Madde 1: A BAŞLIĞI" in part.embedding_text for part in parts)


def test_bos_belge():
    assert chunk_text("").chunks == []



@pytest.mark.skipif(not SHGM_PDF.exists(), reason="PDF data/raw içinde yok")
def test_shgm():
    pages = clean_pages(read_pdf_once(SHGM_PDF))
    result = chunk_pages(pages)
    assert result.format == DocumentFormat.MADDE
    numbers = {t: sorted({c.madde_no for c in result.chunks if c.chunk_type == t}) for t in ChunkType if t in ("Madde", "GeciciMadde")}
    assert numbers == {ChunkType.MADDE: list(range(1, 90)), ChunkType.GECICI_MADDE: [1, 2, 3, 4, 5]}
    assert all(c.madde_baslik for c in result.chunks if c.chunk_type == ChunkType.MADDE)
    assert len({c.bolum for c in result.chunks if c.bolum}) == 8
    assert any("saat 06.00'dan akşam saat 20.00'ye" in c.content for c in result.chunks)  # Üst simge saatler
    assert max(len(c.content) for c in result.chunks) <= MAX_CHARS


@pytest.mark.skipif(not BANKA_PDF.exists(), reason="PDF data/raw içinde yok")
def test_iki_sutunlu_banka_sozlesmesi():
    pages = clean_pages(read_pdf_once(BANKA_PDF))
    text = "\n".join(page.text for page in pages)
    assert "taraflarca" in text and "tarafarca" not in text and "Kefl" not in text
    assert text.index("1.2. Kefil") < text.index("2.1. Sözleşme") < text.index("2.5.3.") < text.index("2.6. Sözleşme")

    result = chunk_pages(pages)
    assert result.format == DocumentFormat.NUMARALI
    assert result.chunks[1].madde_baslik == "1. TARAFLAR"
    assert max(len(c.content) for c in result.chunks) <= MAX_CHARS


@pytest.mark.skipif(not KANUN_PDF.exists(), reason="PDF data/raw içinde yok")
def test_is_kanunu():
    result = chunk_pages(clean_pages(read_pdf_once(KANUN_PDF)))
    assert result.format == DocumentFormat.MADDE

    def numbers(chunk_type):
        return [c.madde_no for c in result.chunks if c.chunk_type == chunk_type and c.parca_no == 1]

    assert numbers(ChunkType.MADDE) == list(range(1, 123))
    assert numbers(ChunkType.EK_MADDE) == [1, 2, 3]
    assert numbers(ChunkType.GECICI_MADDE) == list(range(1, 12))

    titles = {c.madde_no: c.madde_baslik for c in result.chunks if c.chunk_type == ChunkType.MADDE}
    assert titles[8] == "Tanım ve şekil"
    assert titles[63] == "Çalışma süresi"  # Dipnot numarası (25) yapışmamış
    assert titles[55] == "Yıllık izin bakımından çalışılmış gibi sayılan haller"
    assert titles[69] == "Gece süresi ve gece çalışmaları"
    assert not any("Bu madde başlığı" in c.content for c in result.chunks)  # Dipnotlar ayıklanmış
