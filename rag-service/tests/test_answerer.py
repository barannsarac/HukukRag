from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from app.api.routes_ask import get_answerer
from app.ingest.chunk import Chunk
from app.main import app
from app.models import ChunkType, RagAskRequest, RagHistoryItem
from app.rag.answerer import NOT_FOUND, Answerer
from app.rag.llm import LlmError
from app.rag.store import ChunkStore

VECTOR = [1.0, 0.0]


class FakeEmbedder:
    def embed_query(self, question):
        self.question = question
        return VECTOR


class FakeModel:
    name = "sahte"

    def __init__(self, answer):
        self.answer = answer
        self.messages = None

    def generate(self, messages):
        self.messages = messages
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def chunk(sira, madde_no, content, parca_no=1):
    return Chunk(sira, ChunkType.MADDE, madde_no, f"BAŞLIK {madde_no}", "", parca_no, 3, content)


def make(answer, documents):
    store = ChunkStore(QdrantClient(":memory:"), "test")
    for document_id, chunks in documents.items():
        store.replace_document(document_id, chunks, [VECTOR] * len(chunks))
    model = FakeModel(answer)
    return Answerer(FakeEmbedder(), store, model), model


def ask(answerer, document_ids, question="yıllık izin", history=()):
    return answerer.ask(RagAskRequest(question=question, document_ids=document_ids, history=list(history)))


def test_kaynak_numarasi_madde_adina_cevrilir_ve_yalnizca_kullanilan_doner():
    document_id = uuid4()
    answerer, _ = make("25 gündür [1] . Uydurma [9]", {document_id: [chunk(0, 52, "yıllık izin"), chunk(1, 53, "yemek")]})
    response = ask(answerer, [document_id])
    assert response.answer == "25 gündür [Madde 52]. Uydurma"
    assert [(s.madde_no, s.sayfa, s.excerpt) for s in response.sources] == [(52, 3, "yıllık izin")]


@pytest.mark.parametrize("text", [NOT_FOUND, f"Bölümlerde yok. {NOT_FOUND}", "Mola hakkında bir hüküm bulunmamaktadır."])
def test_cevap_yoksa_kaynak_da_donmez(text):
    document_id = uuid4()
    answerer, _ = make(text, {document_id: [chunk(0, 1, "metin")]})
    response = ask(answerer, [document_id])
    assert (response.answer, response.sources) == (NOT_FOUND, [])


def test_yuklenmemis_belgede_model_calistirilmaz():
    answerer, model = make("cevap", {uuid4(): [chunk(0, 1, "metin")]})
    assert ask(answerer, [uuid4()]).answer == NOT_FOUND
    assert model.messages is None


def test_model_yalnizca_kaynak_yazarsa_madde_metni_gosterilir():
    document_id = uuid4()
    answerer, _ = make("[1]", {document_id: [chunk(0, 70, "Kreş yardımı yapılır.")]})
    assert ask(answerer, [document_id]).answer == "Kreş yardımı yapılır. [Madde 70]"


def test_bolunmus_maddenin_devami_da_modele_verilir(monkeypatch):
    monkeypatch.setattr("app.rag.answerer.settings.rag_top_k", 1)
    document_id = uuid4()
    chunks = [chunk(0, 16, "başka"), chunk(1, 17, "izin a) iki hafta,", 1), chunk(2, 17, "b) dört hafta.", 2), chunk(3, 18, "diğer")]
    answerer, model = make("tamam [1]", {document_id: chunks})
    ask(answerer, [document_id], question="izin hafta iki")
    text = model.messages[-1]["content"]
    assert text.index("a) iki hafta") < text.index("b) dört hafta")
    assert "başka" not in text and "diğer" not in text


def test_metin_siniri_asilmaz(monkeypatch):
    monkeypatch.setattr("app.rag.answerer.settings.rag_context_chars", 1000)
    document_id = uuid4()
    answerer, model = make("tamam", {document_id: [chunk(i, i + 1, "x" * 400 + ".") for i in range(5)]})
    assert len(ask(answerer, [document_id]).sources) == 2


def test_belgeler_yalnizca_birden_fazlaysa_ayrilir():
    first, second = uuid4(), uuid4()
    answerer, model = make("tamam", {first: [chunk(0, 1, "izin")], second: [chunk(0, 1, "izin")]})
    ask(answerer, [first])
    assert "Belge 1" not in str(model.messages)
    ask(answerer, [first, second])
    assert "Belge 1" in model.messages[0]["content"] and "Belge 2, Madde 1" in model.messages[1]["content"]


def test_takip_sorusunda_onceki_soru_kullanilir_eski_cevap_kullanilmaz():
    document_id = uuid4()
    answerer, model = make("tamam", {document_id: [chunk(0, 1, "izin")]})
    history = [RagHistoryItem(role="User", content="Yıllık iznim kaç gün?"), RagHistoryItem(role="Assistant", content="ESKİ CEVAP")]
    ask(answerer, [document_id], "Peki 10 yıl çalıştıysam?", history)
    assert "Yıllık iznim kaç gün?" in answerer._embedder.question
    assert "Yıllık iznim kaç gün?" in model.messages[-1]["content"]
    assert "ESKİ CEVAP" not in str(model.messages)


def test_model_calismiyorsa_503_doner():
    document_id = uuid4()
    answerer, _ = make(LlmError("Ollama kapalı"), {document_id: [chunk(0, 1, "izin")]})
    app.dependency_overrides[get_answerer] = lambda: answerer
    try:
        response = TestClient(app).post("/ask", json={"question": "izin", "documentIds": [str(document_id)], "history": []})
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert response.json()["detail"] == "Ollama kapalı"


def test_tekrarlanan_maddeler_silinir():
    document_id = uuid4()
    answerer, _ = make("Şöyle:\n1. Fesih [1]\n2. İptal [1]\n3. Fesih [1]\n4. Fesih [1]", {document_id: [chunk(0, 1, "metin")]})
    assert ask(answerer, [document_id]).answer == "Şöyle:\n1. Fesih [Madde 1]\n2. İptal [Madde 1]"


def test_ceza_satiri_fiil_ve_ceza_olarak_ayrilir():
    document_id = uuid4()
    row = Chunk(0, ChunkType.TABLO, None, "CEZA CETVELİ", "", 1, 20, "Hakaret etmek: 1. kez: 4 gün; 2. kez: İhraç")
    answerer, model = make("tamam [1]", {document_id: [row]})
    response = ask(answerer, [document_id])
    assert "Fiil: Hakaret etmek\nCezalar: 1. kez: 4 gün; 2. kez: İhraç" in model.messages[1]["content"]
    assert "Fiil metnini" in model.messages[0]["content"]
    assert response.sources[0].excerpt == row.content
