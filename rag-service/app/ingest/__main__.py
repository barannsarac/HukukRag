"""Deneme amaçlı komut:

python -m app.ingest ../data/raw/dosya.pdf            chunk özeti
python -m app.ingest ../data/raw/dosya.pdf --tam      chunk'ların tam metni
python -m app.ingest ../data/raw/dosya.pdf --metin    temizlenmiş sayfa metni
"""

import argparse
import sys

from app.ingest.chunker import chunk_pages
from app.ingest.cleaner import clean_pages
from app.ingest.pdf_reader import PdfReadError, read_pdf


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="python -m app.ingest")
    parser.add_argument("pdf")
    parser.add_argument("--tam", action="store_true", help="chunk'ların tam metnini yaz")
    parser.add_argument("--metin", action="store_true", help="temizlenmiş sayfa metnini yaz")
    args = parser.parse_args()

    try:
        pages = clean_pages(read_pdf(args.pdf))
    except (PdfReadError, FileNotFoundError) as error:
        print(f"Hata: {error}")
        return 1

    if args.metin:
        for page in pages:
            print(f"\n===== Sayfa {page.number} =====\n{page.text}")
        return 0

    result = chunk_pages(pages)
    print(f"Format: {result.format}, {len(pages)} sayfa, {len(result.chunks)} chunk")
    for chunk in result.chunks:
        print(f"[{chunk.sira}] s.{chunk.sayfa} {chunk.heading[:80]} (parça {chunk.parca_no}, {len(chunk.content)} karakter)")
        if args.tam:
            print(chunk.content + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
