"""Chunk'ları Qdrant'a yazar ve arar. Arama, anlam ve kelime aramasını birleştirir."""

from dataclasses import asdict, dataclass
from uuid import UUID, uuid5

from qdrant_client import QdrantClient, models

from app.config import settings
from app.ingest.chunk import Chunk
from app.models import ChunkType
from app.rag import keywords

UPSERT_BATCH = 64

MEANING = "anlam"  # Qwen vektörü
KEYWORD = "kelime"  # BM25 vektörü

CANDIDATES = 30  # Her aramadan birleştirmeye giren sonuç sayısı
RRF_K = 60


@dataclass(frozen=True)
class SearchHit:
    chunk_id: UUID
    document_id: UUID
    chunk: Chunk
    score: float  # Sıralamalardan gelen birleşik puan (RRF), benzerlik yüzdesi değildir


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
                id=_point_id(document_id, chunk.sira),
                vector={MEANING: vector, KEYWORD: keywords.document_vector(chunk.embedding_text)},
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

    def search(
        self, question: str, vector: list[float], document_ids: list[UUID], limit: int
    ) -> list[SearchHit]:
        """Yalnızca verilen belgelerde arar. `vector`, sorunun embedding'idir."""
        if not document_ids or not self._client.collection_exists(self._collection):
            return []
        document_filter = models.Filter(must=[_document_condition(document_ids)])
        candidates = max(CANDIDATES, limit)
        result = self._client.query_points(
            self._collection,
            prefetch=[
                models.Prefetch(query=vector, using=MEANING, filter=document_filter, limit=candidates),
                models.Prefetch(
                    query=keywords.query_vector(question), using=KEYWORD, filter=document_filter, limit=candidates
                ),
            ],
            query=models.RrfQuery(rrf=models.Rrf(k=RRF_K)),
            limit=limit,
            with_payload=True,
        )
        return [_to_hit(point, point.score) for point in result.points]

    def next_part(self, hit: SearchHit) -> SearchHit | None:
        """Bölünmüş maddenin sonraki parçası."""
        chunk = hit.chunk
        points = self._client.retrieve(self._collection, [_point_id(hit.document_id, chunk.sira + 1)])
        if not points:
            return None
        following = _to_hit(points[0], hit.score)
        same_section = (following.chunk.chunk_type, following.chunk.heading) == (chunk.chunk_type, chunk.heading)
        return following if same_section and following.chunk.parca_no == chunk.parca_no + 1 else None

    def _ensure_collection(self, vector_size: int) -> None:
        if self._client.collection_exists(self._collection):
            vectors = self._client.get_collection(self._collection).config.params.vectors
            existing = vectors[MEANING].size if isinstance(vectors, dict) and MEANING in vectors else None
            if existing != vector_size:
                raise ValueError(
                    f"'{self._collection}' koleksiyonu bu sürümle uyumlu değil (beklenen boyut {vector_size}, "
                    f"bulunan {existing}). Yeni bir koleksiyon adı verin."
                )
            return
        self._client.create_collection(
            self._collection,
            vectors_config={MEANING: models.VectorParams(size=vector_size, distance=models.Distance.COSINE)},
            sparse_vectors_config={KEYWORD: models.SparseVectorParams(modifier=models.Modifier.IDF)},
        )
        self._client.create_payload_index(self._collection, "document_id", models.PayloadSchemaType.KEYWORD)


def _point_id(document_id: UUID, sira: int) -> str:
    """Aynı chunk her yüklemede aynı kimliği alır."""
    return str(uuid5(document_id, str(sira)))


def _document_condition(document_ids: list[UUID]) -> models.FieldCondition:
    return models.FieldCondition(
        key="document_id", match=models.MatchAny(any=[str(document_id) for document_id in document_ids])
    )


def _to_hit(point: models.ScoredPoint | models.Record, score: float) -> SearchHit:
    payload = dict(point.payload)
    document_id = UUID(payload.pop("document_id"))
    chunk = Chunk(**{**payload, "chunk_type": ChunkType(payload["chunk_type"])})
    return SearchHit(UUID(str(point.id)), document_id, chunk, score)
