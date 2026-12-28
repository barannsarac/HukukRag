"""Soruyu cevaplar: seçilen belgelerde arar, bulunan bölümleri modele verir, kaynakları ekler."""

import re
from dataclasses import replace
from uuid import UUID

from app.config import settings
from app.models import ChunkType, MessageRole, RagAskRequest, RagAskResponse, RagHistoryItem, RagSource
from app.rag.embedder import Embedder
from app.rag.llm import ChatModel
from app.rag.store import ChunkStore, SearchHit

NOT_FOUND = "Seçilen belgelerde bu konuda bir hüküm bulunamadı."

SYSTEM_PROMPT = f"""Sen toplu iş sözleşmesi, kanun ve sözleşme metinleri hakkındaki soruları cevaplayan bir asistansın.

Kurallar:
1. Yalnızca verilen bölümlerde yazanlara dayan. Kendi bilgini ekleme, tahmin yürütme.
2. Her bilginin sonuna dayandığı bölümün numarasını köşeli parantezle yaz: [1] ya da [2].
3. Bölümler ilgi sırasına göre dizilidir, en ilgilisi [1] numaradır. Sorudaki durumu birebir anlatan bölümü bul ve yalnızca onu kullan. Benzer ama farklı bir durumun kuralını cevap olarak verme.
4. Sayıları, süreleri ve tutarları bölümde yazdığı gibi aktar. Hesaplama yapma.
5. Cevap duruma göre değişiyorsa (hizmet süresi, kaçıncı kez olduğu gibi) bölümdeki seçeneklerin hepsini tek tek, hiçbirini atlamadan ve özetlemeden listele.
6. Bölümlerde sorunun cevabı yoksa yalnızca şunu yaz: {NOT_FOUND}
7. Türkçe ve açık yaz. Doğrudan cevapla başla, sorulmayan konuları ekleme."""

MULTI_DOCUMENT_RULE = """
- Bölümler farklı belgelerden geliyor. Her belgenin cevabını ayrı yaz: "Belge 1: ...", "Belge 2: ..."."""

# Benzer satırlar (hakaret / saygısızlık) karışmasın diye model önce satırın adını yazar
TABLE_RULE = """
- "Fiil:" ile başlayan bölümler bir ceza tablosunun satırlarıdır. Cevaba, sorudaki davranışla aynı olan satırın Fiil metnini aynen yazarak başla, sonra yalnızca o satırın cezalarını sırayla listele."""

PREVIOUS_QUESTIONS = 2

# Model kural 6'daki cümleyi bazen değiştirerek yazıyor
_NOT_FOUND = re.compile(r"hüküm (?:bulunamadı|bulunmamaktadır|yoktur|yer almamaktadır)")
_CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


class Answerer:
    def __init__(self, embedder: Embedder, store: ChunkStore, model: ChatModel):
        self._embedder = embedder
        self._store = store
        self._model = model

    def ask(self, request: RagAskRequest) -> RagAskResponse:
        query = _search_text(request.question, request.history)
        hits = _fit_context(self._search(query, request))
        if not hits:
            return RagAskResponse(answer=NOT_FOUND, model_name=self._model.name, sources=[])

        text = self._model.generate(_messages(request, hits))
        text = _remove_repeats(text)
        answer, cited = _resolve_citations(text, hits)
        if not cited and _NOT_FOUND.search(text):
            return RagAskResponse(answer=NOT_FOUND, model_name=self._model.name, sources=[])
        # Kaynaklı bir cevabın sonuna "bulunamadı" cümlesini de eklediği oluyor
        answer = answer.replace(NOT_FOUND, "").strip()
        if cited and not _CITATION.sub("", text).strip(" .\n"):
            # Model yalnızca kaynağı yazdıysa maddenin kendisi gösterilir
            answer = "\n\n".join(f"{hit.chunk.content} [{_label(hit)}]" for hit in cited)

        return RagAskResponse(
            answer=answer,
            model_name=self._model.name,
            # Model kaynak yazmadıysa okuduğu bütün bölümler gösterilir
            sources=[_to_source(hit) for hit in cited or hits],
        )


    def _search(self, query: str, request: RagAskRequest) -> list[SearchHit]:
        found = self._store.search(
            query, self._embedder.embed_query(query), request.document_ids, settings.rag_top_k
        )
        hits: list[SearchHit] = []
        merged: set[UUID] = set()
        for hit in found:
            if hit.chunk_id in merged:
                continue
            # Virgülle biten parça bir listenin ortasından bölünmüştür, devamı olmadan eksik cevap verilir
            if hit.chunk.content.rstrip().endswith((",", ";", ":")) and (rest := self._store.next_part(hit)):
                merged.add(rest.chunk_id)
                hits = [other for other in hits if other.chunk_id != rest.chunk_id]
                hit = replace(hit, chunk=replace(hit.chunk, content=f"{hit.chunk.content}\n{rest.chunk.content}"))
            hits.append(hit)
        return hits


def _search_text(question: str, history: list[RagHistoryItem]) -> str:
    """ "Peki 10 yıl çalıştıysam?" tek başına aranamaz, önceki soru da eklenir."""
    previous = [item.content for item in history if item.role == MessageRole.USER]
    return f"{previous[-1]}\n{question}" if previous else question


def _fit_context(hits: list[SearchHit]) -> list[SearchHit]:
    """Sabit sayı yerine metin sınırı: kısa tablo satırlarından daha çok, uzun maddelerden daha az girer."""
    selected: list[SearchHit] = []
    total = 0
    for hit in hits:
        total += len(hit.chunk.heading) + len(hit.chunk.content)
        if selected and total > settings.rag_context_chars:
            break
        selected.append(hit)
    return selected


def _messages(request: RagAskRequest, hits: list[SearchHit]) -> list[dict[str, str]]:
    # Aynı madde iki belgede de olabilir, model karıştırmasın diye belge de belirtilir
    documents = list(dict.fromkeys(hit.document_id for hit in hits))
    sections = []
    for number, hit in enumerate(hits, start=1):
        document = f"Belge {documents.index(hit.document_id) + 1}, " if len(documents) > 1 else ""
        sections.append(f"[{number}] {document}{hit.chunk.heading}\n{_section_text(hit)}")

    # Eski cevaplar verilmez: küçük model yeni soruyu cevaplamak yerine onları kopyalıyor
    previous = [item.content for item in request.history if item.role == MessageRole.USER]
    text = "BÖLÜMLER:\n\n" + "\n\n".join(sections)
    if previous:
        text += "\n\nÖNCEKİ SORULAR (yalnızca konuyu anlamak için):\n" + "\n".join(previous[-PREVIOUS_QUESTIONS:])
    text += f"\n\nSORU: {request.question}"

    system = SYSTEM_PROMPT
    if len(documents) > 1:
        system += MULTI_DOCUMENT_RULE
    if "\nFiil: " in text:
        system += TABLE_RULE
    return [{"role": "system", "content": system}, {"role": "user", "content": text}]


def _section_text(hit: SearchHit) -> str:
    label, separator, penalties = hit.chunk.content.partition(": 1. kez: ")
    if hit.chunk.chunk_type != ChunkType.TABLO or not separator:
        return hit.chunk.content
    return f"Fiil: {label}\nCezalar: 1. kez: {penalties}"


def _remove_repeats(text: str) -> str:
    """Küçük model bazen aynı maddeyi tekrarlayıp durur, yalnızca ilki kalır."""
    seen: set[str] = set()
    lines = []
    for line in text.split("\n"):
        key = re.sub(r"^\W*(?:\d+[.)])?\W*", "", line)
        if key and key in seen:
            continue
        seen.add(key)
        lines.append(line)
    return "\n".join(lines)


def _resolve_citations(text: str, hits: list[SearchHit]) -> tuple[str, list[SearchHit]]:
    """[2] yerine [Madde 52] yazar. Modelin uydurduğu numaralar silinir."""
    cited: list[SearchHit] = []

    def replace(match: re.Match) -> str:
        labels = []
        for number in map(int, match.group(1).split(",")):
            if not 1 <= number <= len(hits):
                continue
            hit = hits[number - 1]
            if hit not in cited:
                cited.append(hit)
            if (label := f"[{_label(hit)}]") not in labels:
                labels.append(label)
        return " ".join(labels)

    answer = _CITATION.sub(replace, text)
    return re.sub(r" +([.,;])", r"\1", answer).strip(), cited


def _label(hit: SearchHit) -> str:
    return hit.chunk.heading.split(":")[0] if hit.chunk.madde_no is not None else hit.chunk.heading


def _to_source(hit: SearchHit) -> RagSource:
    return RagSource(
        chunk_id=hit.chunk_id,
        document_id=hit.document_id,
        chunk_type=hit.chunk.chunk_type,
        madde_no=hit.chunk.madde_no,
        madde_baslik=hit.chunk.madde_baslik,
        sayfa=hit.chunk.sayfa,
        excerpt=hit.chunk.content,
        score=hit.score,
    )
