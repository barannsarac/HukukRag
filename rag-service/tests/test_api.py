from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.models import RagAskRequest, RagSource


def test_health():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_csharp_istegi_okunur():
    request = RagAskRequest.model_validate(
        {
            "question": "İzin kaç gün?",
            "documentIds": [str(uuid4())],
            "history": [{"role": "User", "content": "Merhaba"}],
        }
    )
    assert len(request.document_ids) == 1


def test_kaynak_csharpin_bekledigi_adlarla_yazilir():
    source = RagSource(
        chunk_id=uuid4(), document_id=uuid4(), chunk_type="GeciciMadde", madde_no=1,
        madde_baslik="Geçiş", sayfa=18, excerpt="...", score=0.9,
    )
    data = source.model_dump(mode="json", by_alias=True)
    assert set(data) == {
        "chunkId", "documentId", "chunkType", "maddeNo", "maddeBaslik", "sayfa", "excerpt", "score",
    }
    assert data["chunkType"] == "GeciciMadde"
