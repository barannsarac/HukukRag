"""Metni Ollama'daki Qwen embedding modeliyle vektöre çevirir."""

import httpx

from app.config import settings

BATCH_SIZE = 16

# Qwen3-Embedding sorularda görev açıklaması bekler, belgelerde beklemez
QUERY_INSTRUCTION = "Given a question about a Turkish legal document, retrieve the passages that answer the question"


class EmbeddingError(Exception):
    pass


class Embedder:
    def __init__(self, host: str = settings.ollama_host, model: str = settings.embed_model):
        self._url = f"{host.rstrip('/')}/api/embed"
        self._model = model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), BATCH_SIZE):
            vectors += self._embed(texts[start : start + BATCH_SIZE])
        return vectors

    def embed_query(self, question: str) -> list[float]:
        return self._embed([f"Instruct: {QUERY_INSTRUCTION}\nQuery:{question}"])[0]

    def _embed(self, texts: list[str]) -> list[list[float]]:
        try:
            # truncate=False: sığmayan metin sessizce kesilmesin, hata versin
            response = httpx.post(
                self._url, json={"model": self._model, "input": texts, "truncate": False}, timeout=300
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            raise EmbeddingError(f"Embedding üretilemedi: {error.response.text}") from error
        except httpx.HTTPError as error:
            raise EmbeddingError(f"Ollama'ya ulaşılamadı ({self._url}): {error}") from error
        return response.json()["embeddings"]
