"""Bütün chunklama yöntemlerinin ortak modelleri. Sonraki adımlar belgenin formatını bilmez."""

from dataclasses import dataclass, field
from enum import StrEnum

from app.models import ChunkType


class DocumentFormat(StrEnum):
    MADDE = "Madde"        # TİS, kanun, yönetmelik
    NUMARALI = "Numarali"  # "5. ÖDEME KOŞULLARI", "5.1."
    PARAGRAF = "Paragraf"  # Belirgin yapısı olmayan metin


@dataclass(frozen=True)
class Line:
    text: str
    page: int
    is_table_row: bool = False


@dataclass
class Section:
    """Belgenin bir maddesi ya da başlığı. Uzunsa birkaç chunk'a bölünür."""

    chunk_type: ChunkType
    no: int | None
    title: str
    bolum: str
    page: int
    lines: list[Line] = field(default_factory=list)


@dataclass(frozen=True)
class Chunk:
    sira: int  # Belge içindeki sırası, 0'dan başlar
    chunk_type: ChunkType
    madde_no: int | None
    madde_baslik: str
    bolum: str
    parca_no: int  # Uzun madde bölündüyse kaçıncı parça, 1'den başlar
    sayfa: int
    content: str

    @property
    def heading(self) -> str:
        prefix = {
            ChunkType.MADDE: "Madde",
            ChunkType.GECICI_MADDE: "Geçici Madde",
            ChunkType.EK_MADDE: "Ek Madde",
        }.get(self.chunk_type)
        if prefix is None:
            return self.madde_baslik
        return f"{prefix} {self.madde_no}" + (f": {self.madde_baslik}" if self.madde_baslik else "")

    @property
    def embedding_text(self) -> str:
        """Vektöre çevrilecek metin. Başlık eklenir, yoksa bölünen parçanın konusu anlaşılmaz."""
        return "\n".join(part for part in (self.bolum, self.heading, self.content) if part)
