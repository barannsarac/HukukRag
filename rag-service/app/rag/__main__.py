"""Deneme amaçlı komut:

python -m app.rag ekle ../data/raw/dosya.pdf
python -m app.rag ara "İşe geç gelmenin cezası ne?" ../data/raw/dosya.pdf [başka.pdf ...]

Gerçek kullanımda belge kimliği C# tarafından gelir. Burada dosya adından üretilir.
"""

import argparse
import sys
import time
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

from app.config import settings
from app.ingest.pdf_reader import PdfReadError
from app.rag.embedder import Embedder, EmbeddingError
from app.rag.indexer import index_document
from app.rag.store import ChunkStore, create_client


def document_id_of(path: Path) -> UUID:
    return uuid5(NAMESPACE_URL, path.name)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="python -m app.rag")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("ekle", help="PDF'i Qdrant'a yükle")
    add.add_argument("pdf", type=Path)
    search = commands.add_parser("ara", help="yüklenmiş belgelerde ara")
    search.add_argument("soru")
    search.add_argument("pdf", type=Path, nargs="+", help="aranacak belgeler")
    args = parser.parse_args()

    store = ChunkStore(create_client())
    try:
        if args.command == "ekle":
            started = time.perf_counter()
            count = index_document(document_id_of(args.pdf), args.pdf, Embedder(), store)
            print(f"{args.pdf.name}: {count} chunk yüklendi ({time.perf_counter() - started:.0f} sn)")
            return 0

        names = {document_id_of(path): path.name for path in args.pdf}
        for hit in store.search(
            args.soru, Embedder().embed_query(args.soru), list(names), settings.rag_top_k
        ):
            print(f"\n{hit.score:.4f}  {names[hit.document_id]}  s.{hit.chunk.sayfa}  {hit.chunk.heading}")
            print("       " + " ".join(hit.chunk.content.split())[:200])
    except (PdfReadError, EmbeddingError, FileNotFoundError) as error:
        print(f"Hata: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
