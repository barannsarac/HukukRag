"""C# API ile paylaşılan sözleşme.

Alan adları backend/HukukRag.Core/DTOs/RagDtos.cs ile aynı olmalıdır.
Python'da snake_case yazılır, JSON'da C#'ın beklediği camelCase'e çevrilir.
"""

from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ChunkType(StrEnum):
    MADDE = "Madde"
    GECICI_MADDE = "GeciciMadde"
    TABLO = "Tablo"
    IMZA = "Imza"
    METIN = "Metin"
    EK_MADDE = "EkMadde"


class MessageRole(StrEnum):
    USER = "User"
    ASSISTANT = "Assistant"


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class RagHistoryItem(ApiModel):
    role: MessageRole
    content: str


class RagAskRequest(ApiModel):
    question: str = Field(min_length=1)
    document_ids: list[UUID] = Field(min_length=1)
    history: list[RagHistoryItem] = []


class RagSource(ApiModel):
    chunk_id: UUID
    document_id: UUID
    chunk_type: ChunkType
    madde_no: int | None
    madde_baslik: str
    sayfa: int | None
    excerpt: str
    score: float


class RagAskResponse(ApiModel):
    answer: str
    model_name: str
    sources: list[RagSource]
