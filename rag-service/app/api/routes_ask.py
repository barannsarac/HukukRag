from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from qdrant_client.http.exceptions import ApiException

from app.models import RagAskRequest, RagAskResponse
from app.rag.answerer import Answerer
from app.rag.embedder import Embedder, EmbeddingError
from app.rag.llm import ChatModel, LlmError
from app.rag.store import ChunkStore, create_client

router = APIRouter(tags=["Soru"])


@lru_cache
def get_answerer() -> Answerer:
    return Answerer(Embedder(), ChunkStore(create_client()), ChatModel())


@router.post("/ask")
def ask(request: RagAskRequest, answerer: Annotated[Answerer, Depends(get_answerer)]) -> RagAskResponse:
    """Seçilen belgelere dayanarak soruyu cevaplar."""
    try:
        return answerer.ask(request)
    except (EmbeddingError, LlmError) as error:
        raise HTTPException(503, str(error)) from error
    except ApiException as error:
        raise HTTPException(503, "Qdrant'a ulaşılamadı") from error
