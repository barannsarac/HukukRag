"""Chunk'ları Qdrant'a yazar ve arar."""

from dataclasses import asdict, dataclass
from uuid import UUID, uuid5

from qdrant_client import QdrantClient, models

from app.config import settings
from app.ingest.chunk import Chunk
from app.models import ChunkType

UPSERT_BATCH = 64


@dataclass(frozen=True)
class SearchHit:
    chunk_id: UUID
    document_id: UUID
    chunk: Chunk
    score: float


def create_client() -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key or None, timeout=30)


class ChunkStore:
    def __init__(self, client: QdrantClient, collection: str = settings.qdrant_collection):
        self._client = client
        self._collection = collection

    def replace_document(self, document_id: UUID, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        """Belgenin chunk'larını yazar, önceki yüklemeden kalanları siler."""
        if not chunks:
            raise ValueError("Yazılacak chunk yok")
        self._ensure_collection(len(vectors[0]))
        points = [
            models.PointStruct(
                id=str(uuid5(document_id, str(chunk.sira))),  # Aynı chunk her yüklemede aynı kimliği alır
                vector=vector,
                payload={"document_id": str(document_id), **asdict(chunk)},
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        for start in range(0, len(points), UPSERT_BATCH):
            self._client.upsert(self._collection, points[start : start + UPSERT_BATCH], wait=True)

        # Eskiler en son silinir, böylece yükleme yarıda kalırsa belge boş kalmaz
        stale = models.Filter(
            must=[_document_condition([document_id])],
            must_not=[models.HasIdCondition(has_id=[point.id for point in points])],
        )
        self._client.delete(self._collection, models.FilterSelector(filter=stale), wait=True)

    def delete_document(self, document_id: UUID) -> None:
        if self._client.collection_exists(self._collection):
            selector = models.FilterSelector(filter=models.Filter(must=[_document_condition([document_id])]))
            self._client.delete(self._collection, selector, wait=True)

    def count(self, document_id: UUID) -> int:
        if not self._client.collection_exists(self._collection):
            return 0
        document_filter = models.Filter(must=[_document_condition([document_id])])
        return self._client.count(self._collection, count_filter=document_filter, exact=True).count

    def search(self, vector: list[float], document_ids: list[UUID], limit: int) -> list[SearchHit]:
        """Yalnızca verilen belgelerde arar."""
        if not document_ids or not self._client.collection_exists(self._collection):
            return []
        result = self._client.query_points(
            self._collection,
            query=vector,
            query_filter=models.Filter(must=[_document_condition(document_ids)]),
            limit=limit,
            with_payload=True,
        )
        return [_to_hit(point) for point in result.points]

    def _ensure_collection(self, vector_size: int) -> None:
        if self._client.collection_exists(self._collection):
            existing = self._client.get_collection(self._collection).config.params.vectors.size
            if existing != vector_size:
                raise ValueError(
                    f"'{self._collection}' koleksiyonu {existing} boyutlu, embedding modeli {vector_size} "
                    "üretiyor. Model değiştiyse yeni bir koleksiyon adı verin."
                )
            return
        self._client.create_collection(
            self._collection,
            vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
        )
        self._client.create_payload_index(self._collection, "document_id", models.PayloadSchemaType.KEYWORD)


def _document_condition(document_ids: list[UUID]) -> models.FieldCondition:
    return models.FieldCondition(
        key="document_id", match=models.MatchAny(any=[str(document_id) for document_id in document_ids])
    )


def _to_hit(point: models.ScoredPoint) -> SearchHit:
    payload = dict(point.payload)
    document_id = UUID(payload.pop("document_id"))
    chunk = Chunk(**{**payload, "chunk_type": ChunkType(payload["chunk_type"])})
    return SearchHit(UUID(str(point.id)), document_id, chunk, point.score)
