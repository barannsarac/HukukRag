"""Metni kelime aramasında kullanılacak seyrek vektöre çevirir (BM25).

Anlam araması "işe geç gelmek" gibi birebir geçen ifadeleri kaçırabiliyor, kelime araması bunu tamamlar.
Kelimelerin nadirliğini (IDF) Qdrant hesaplar.
"""

import re
from collections import Counter
from zlib import crc32

from qdrant_client import models

from app.ingest.patterns import lower_tr

# Türkçede ekler sona gelir, ilk 5 harf kökün yerini tutar: "gelmenin" ve "gelmek" -> "gelme"
PREFIX_LENGTH = 5

K1 = 1.2
B = 0.75
AVERAGE_LENGTH = 110  # Chunk başına yaklaşık kelime sayısı (üç belgede ölçülen: 99)


def tokens(text: str) -> list[str]:
    return [word[:PREFIX_LENGTH] for word in re.findall(r"\w+", lower_tr(text))]


def document_vector(text: str) -> models.SparseVector:
    words = tokens(text)
    length_factor = K1 * (1 - B + B * len(words) / AVERAGE_LENGTH)
    return _to_sparse({word: n * (K1 + 1) / (n + length_factor) for word, n in Counter(words).items()})


def query_vector(text: str) -> models.SparseVector:
    return _to_sparse({word: 1.0 for word in tokens(text)})


def _to_sparse(weights: dict[str, float]) -> models.SparseVector:
    by_index: dict[int, float] = {}
    for word, weight in weights.items():
        index = crc32(word.encode("utf-8"))
        by_index[index] = by_index.get(index, 0.0) + weight
    return models.SparseVector(indices=list(by_index), values=list(by_index.values()))
