from uuid import uuid4

import pytest
from qdrant_client import QdrantClient

from app.ingest.chunk import Chunk
from app.models import ChunkType
from app.rag.keywords import tokens
from app.rag.store import ChunkStore

X, Y = [1.0, 0.0], [0.0, 1.0]


def make_chunk(sira: int, content: str = "metin") -> Chunk:
    return Chunk(sira, ChunkType.MADDE, sira + 1, "BAŞLIK", "BİRİNCİ BÖLÜM", 1, 3, content)


@pytest.fixture
def store():
    return ChunkStore(QdrantClient(":memory:"), "test")


def test_en_yakin_chunk_butun_alanlariyla_doner(store):
    document_id = uuid4()
    chunks = [make_chunk(0, "izin"), make_chunk(1, "ceza")]
    store.replace_document(document_id, chunks, [X, Y])
    hits = store.search("soru", Y, [document_id], limit=1)
    assert [hit.chunk for hit in hits] == [chunks[1]]
    assert hits[0].document_id == document_id


def test_yalnizca_secilen_belgelerde_aranir(store):
    first, second = uuid4(), uuid4()
    store.replace_document(first, [make_chunk(0)], [X])
    store.replace_document(second, [make_chunk(0)], [X])
    assert {hit.document_id for hit in store.search("soru", X, [second], limit=10)} == {second}
    assert len(store.search("soru", X, [first, second], limit=10)) == 2
    assert store.search("soru", X, [], limit=10) == []


def test_tekrar_yuklenen_belgenin_eskileri_silinir(store):
    document_id, other = uuid4(), uuid4()
    store.replace_document(other, [make_chunk(0)], [X])
    store.replace_document(document_id, [make_chunk(i) for i in range(3)], [X, X, X])
    store.replace_document(document_id, [make_chunk(0, "yeni")], [X])
    hits = store.search("soru", X, [document_id], limit=10)
    assert [hit.chunk.content for hit in hits] == ["yeni"]
    assert store.count(other) == 1  # Başka belgeye dokunulmaz


def test_belge_silinir(store):
    document_id = uuid4()
    assert store.count(document_id) == 0  # Koleksiyon henüz yokken de çalışır
    store.replace_document(document_id, [make_chunk(0)], [X])
    store.delete_document(document_id)
    assert store.count(document_id) == 0


def test_farkli_boyutlu_model_reddedilir(store):
    store.replace_document(uuid4(), [make_chunk(0)], [X])
    with pytest.raises(ValueError, match="koleksiyon"):
        store.replace_document(uuid4(), [make_chunk(0)], [[1.0, 0.0, 0.0]])


def test_birebir_gecen_kelime_anlam_aramasini_tamamlar(store):
    document_id = uuid4()
    chunks = [make_chunk(0, "yıllık izin"), make_chunk(1, "yemek yardımı"), make_chunk(2, "işe geç gelmek")]
    store.replace_document(document_id, chunks, [X, [0.9, 0.1], [0.8, 0.2]])
    assert store.search("bilinmeyen", X, [document_id], limit=1)[0].chunk.sira == 0
    assert store.search("İşe geç gelmenin cezası", X, [document_id], limit=1)[0].chunk.sira == 2


def test_kelime_aramasi_da_secilen_belgeyle_sinirli(store):
    first, second = uuid4(), uuid4()
    store.replace_document(first, [make_chunk(0, "işe geç gelmek")], [X])
    store.replace_document(second, [make_chunk(0, "yıllık izin")], [X])
    assert {hit.document_id for hit in store.search("geç gelmek", X, [second], limit=10)} == {second}


def test_turkce_ekler_ayni_koke_iner():
    assert tokens("İŞE geç gelmenin") == tokens("işe geç gelmek")
