from app.ingest.cleaner import clean_pages
from app.ingest.pdf_reader import Page


def clean_one(text: str) -> str:
    return clean_pages([Page(1, text)])[0].text


def test_tekrarlanan_baslik_ve_sayfa_numarasi_silinir():
    pages = [Page(n, f"2. DÖNEM TİS\nİçerik {'abcd'[n - 1]}\nDevam {'abcd'[n - 1]}\n{n}") for n in range(1, 5)]
    assert clean_pages(pages)[2].text == "İçerik c\nDevam c"


def test_madde_basligi_her_sayfanin_basinda_olsa_da_silinmez():
    pages = [Page(n, f"Madde {n}\nMetin {'abcd'[n - 1]}\nx\ny\nz{'abcd'[n - 1]}") for n in range(1, 5)]
    assert all(page.text.startswith(f"Madde {page.number}\n") for page in clean_pages(pages))


def test_sayfa_ortasindaki_sayi_korunur():
    assert clean_one("Gün sayısı\n14\nolarak uygulanır\nson") == "Gün sayısı\n14\nolarak uygulanır\nson"


def test_fazla_bosluklar_teke_iner():
    assert clean_one("İşverenin,        yukarıdaki   hallerde") == "İşverenin, yukarıdaki hallerde"


def test_bolunmus_kelimeler_birlesir():
    assert clean_one("toplu iş sözleş-\nmesi") == "toplu iş sözleşmesi"
    assert clean_one("HAVA-\nİŞ Sendikası") == "HAVA-İŞ Sendikası"


def test_parcali_turkce_harfler_birlesir():
    assert clean_one("u\u0308cret") == "ücret"
