"""Bir PDF'i baştan sona işler: oku, temizle, chunkla, vektöre çevir, Qdrant'a yaz."""

from pathlib import Path
from uuid import UUID

from app.ingest.chunker import chunk_pages
from app.ingest.cleaner import clean_pages
from app.ingest.pdf_reader import read_pdf
from app.models import ChunkType
from app.rag.embedder import Embedder
from app.rag.store import ChunkStore


def index_document(document_id: UUID, path: Path, embedder: Embedder, store: ChunkStore) -> int:
    """Yazılan chunk sayısını döner."""
    chunks = chunk_pages(clean_pages(read_pdf(path))).chunks
    # İmza bölümünde yalnızca isimler var, sorulara cevap olmaz
    chunks = [chunk for chunk in chunks if chunk.chunk_type != ChunkType.IMZA]
    vectors = embedder.embed_documents([chunk.embedding_text for chunk in chunks])
    store.replace_document(document_id, chunks, vectors)
    return len(chunks)
