# HukukRag — Sıfırdan Yeniden Yapım Yol Haritası

> Hedef: Toplu İş Sözleşmeleri (TİS) ve benzeri hukuki belgeler üzerinde, **madde bazlı kaynak gösteren**,
> ölçülebilir başarıya sahip bir RAG (Retrieval-Augmented Generation) sistemi — bitirme projesi olarak teslim edilebilir hâlde.

---

## 0. Önceki Sürümden Çıkarılan Dersler

Masaüstündeki eski parçalar incelendi:

| Parça | Konum | Ne yapıyordu | Sorun |
|---|---|---|---|
| Chunking | `chunktesting/TisChunkingPipeline.cs` | PDF → metin → `Madde N` regex ile böl | Türkçe karakter bozulması (`Ge�ici`), ayrı dilde (C#) olduğu için JSON dışa aktarıp Python'a taşıma gerekti |
| Vektör yükleme | `chunktesting/upload_to_qdrant.py` | Ollama `qwen3-embedding` → Qdrant Cloud | Elle çalıştırılan betik, tekrar çalıştırınca kopya kayıt riski |
| RAG API | `chunktesting/rag_api.py` | FastAPI, `/ask`, `/ask-stream`, `/ingest`, `/documents` | **API anahtarı kodun içinde**, `on_event` (eskimiş), test yok |
| Ana API | (SozlesmeRagApi, C#) | Auth, SignalR, sohbet geçmişi | Ayrı yerde, bu klasörde yok |
| Frontend | `RagApiFronted/` (Angular 22) | Chat, belge listesi, yükleme, login, roller | İyi bir temel — tasarım yeniden kullanılabilir |

> ⚠️ **Güvenlik:** Qdrant Cloud API anahtarı `chunktesting/upload_to_qdrant.py` içinde commit'lenmiş ve
> repo'nun GitHub remote'u var. Anahtarı Qdrant panelinden **iptal edip yenisini oluştur**, yeni projede
> anahtarları yalnızca `.env` dosyasında tut.

**Ana kararlar:**
1. Tüm RAG mantığı (PDF okuma, chunking, embedding, arama, cevap üretme) **tek bir Python servisinde** toplanır.
2. C# API yalnızca kullanıcı/yetki, sohbet geçmişi, belge meta verisi ve SignalR'dan sorumlu olur.
3. **Entity'ler (veri modeli) ilk iş olarak tanımlanır**; C# ve Python aynı alan adlarını kullanır.
4. Angular frontend eski tasarımdan yararlanılarak temiz kurulur.
5. Docker kullanılmaz: Ollama Windows kurulumuyla, Qdrant Windows sürümüyle (veya Qdrant Cloud ücretsiz katman), veritabanı kurulu SQL Server Express (`.\SQLEXPRESS`) üzerinde çalışır.
6. Başarı **sayılarla ölçülür** (değerlendirme seti) — tezin en güçlü bölümü bu olacak.

---

## 1. Hedef Mimari

```
┌──────────────┐   HTTP/SignalR   ┌──────────────────┐   HTTP   ┌────────────────────┐
│ Angular (web)│ ───────────────▶ │ ASP.NET Core API │ ───────▶ │ Python RAG servisi │
│  :4200       │ ◀─────────────── │  :5144           │ ◀─────── │ (FastAPI) :8000    │
└──────────────┘   stream tokens  └────────┬─────────┘          └───┬───────────┬────┘
                                           │                        │           │
                                    ┌──────▼──────┐          ┌──────▼─────┐ ┌───▼────┐
                                    │ SQL Server  │          │  Qdrant    │ │ Ollama │
                                    │ (kullanıcı, │          │ (vektörler)│ │ (LLM + │
                                    │  geçmiş)    │          └────────────┘ │ embed) │
                                    └─────────────┘                         └────────┘
```

## 2. Klasör Yapısı

```
HukukRagBitirme/
├── ROADMAP.md
├── README.md
├── .env.example            # gerçek .env git'e girmez
├── .gitignore
├── data/
│   ├── raw/                # orijinal PDF'ler
│   └── eval/               # soru-cevap değerlendirme seti (JSON)
├── rag-service/            # Python (FastAPI)
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py       # pydantic-settings, .env'den okur
│   │   ├── ingest/         # pdf_reader.py, cleaner.py, chunker.py
│   │   ├── retrieval/      # embedder.py, vector_store.py, reranker.py
│   │   ├── generation/     # prompts.py, llm.py
│   │   └── api/            # routes_ask.py, routes_documents.py
│   ├── eval/               # run_eval.py, metrics.py
│   ├── tests/
│   └── pyproject.toml
├── backend/                # ASP.NET Core Web API (katmanlı, bkz. Aşama 1)
│   └── HukukRag.Api/
├── frontend/               # Angular
└── docs/                   # tez, ara rapor, diyagramlar, sunum görselleri
```

---

## 3. Aşamalar

Süreler haftalık ~10–15 saat çalışmaya göre tahmindir.

### Aşama 0 — Kurulum ve Temel (1. hafta)
- [ ] `git init`, `.gitignore` (`.env`, `node_modules`, `bin/`, `obj/`, `__pycache__`, `.venv`)
- [ ] Yeni GitHub repo (private) + ilk commit
- [ ] `.env.example` (QDRANT_URL, QDRANT_API_KEY, OLLAMA_HOST, EMBED_MODEL, CHAT_MODEL …)
- [ ] Ollama'yı Windows kurulum dosyasıyla kur (ollama.com), `ollama --version` ile kontrol et
- [ ] Qdrant: GitHub releases'tan Windows `.zip` sürümünü indir ve çalıştır (`localhost:6333/dashboard`) — ya da Qdrant Cloud ücretsiz katmanında yeni (yeni anahtarlı) bir cluster
- [ ] SSMS'ten `HukukRagDb` veritabanına bağlanabildiğini kontrol et
- [ ] Modeller (4 GB VRAM'e göre seçildi): `ollama pull qwen3.5:4b` (cevap üretme) ve `ollama pull qwen3-embedding:0.6b` (embedding)
- [ ] Karşılaştırma için yedek modeller: `gemma4:e4b` (LLM), `bge-m3` (embedding)
- [ ] `data/raw/` içine örnek TİS PDF'lerini koy (SHGM TİS vb.)

**Bitti sayılır:** Ollama iki modeli de çalıştırıyor, Qdrant dashboard açılıyor, SQL Server Express'e SSMS'ten bağlanılıyor.

### Aşama 1 — Veri Modeli / Entity'ler (1.–2. hafta, en fazla birkaç gün)
Amaç: Tüm servislerin konuşacağı veriyi baştan netleştirmek. Sadece entity + migration; endpoint'ler Aşama 7'de.

**SQL Server'da tutulanlar (C#, EF Core):**

| Entity | Alanlar | Not |
|---|---|---|
| `User` | Id, Email, PasswordHash, FullName, Role (Admin/User), CreatedAt | |
| `Document` | Id, Title, FileName, DocumentType (TİS/Kanun/Diğer), Status (Processing/Ready/Failed), PageCount, ChunkCount, ErrorMessage, UploadedById → User, UploadedAt | Qdrant'taki `document_id` = bu Id |
| `ChatSession` | Id, UserId → User, Title, CreatedAt, UpdatedAt | |
| `ChatSessionDocument` | ChatSessionId, DocumentId | Sohbette hangi belgeler seçili (çoka-çok) |
| `Message` | Id, ChatSessionId, Role (User/Assistant), Content, ModelName, LatencyMs, CreatedAt | |
| `MessageSource` | Id, MessageId, DocumentId, ChunkId, MaddeNo, MaddeBaslik, Excerpt, Score | Cevabın dayandığı maddeler — kaynak kartları buradan |
| `Feedback` | Id, MessageId, IsHelpful, Comment, CreatedAt | Opsiyonel; tezde kullanıcı memnuniyeti verisi olur |

**Qdrant'ta tutulan (Python, pydantic şeması):**
- `Chunk` payload: `chunk_id`, `document_id`, `belge_adi`, `bolum`, `madde_no`, `madde_baslik`, `chunk_type` (Madde/GeciciMadde/Tablo/Imza), `parca_no`, `sayfa`, `content`
- Chunk'lar SQL'e kopyalanmaz (tek doğruluk kaynağı Qdrant); SQL tarafı yalnızca `MessageSource` ile referans verir.

**Katmanlı mimari (.NET 10 LTS, Visual Studio 2026) — kuruldu:**

```
backend/HukukRag.slnx
├── HukukRag.Core        (Class Library)  → referans yok
│   ├── Entities/        BaseEntity, User, Document, ChatSession, Message, MessageSource, Feedback
│   ├── Enums/           UserRole, DocumentStatus, DocumentType, MessageRole
│   ├── DTOs/            istek/cevap modelleri
│   ├── Repositories/    IGenericRepository<T>, IDocumentRepository … (arayüzler)
│   ├── Services/        IAuthService, IDocumentService, IChatService, IRagClient (arayüzler)
│   └── UnitOfWorks/     IUnitOfWork
├── HukukRag.DataAccess  (Class Library)  → Core
│   ├── Context/         AppDbContext
│   ├── Configurations/  Fluent API (IEntityTypeConfiguration<T>)
│   ├── Repositories/    GenericRepository<T> ve özel repository'ler
│   ├── UnitOfWorks/     UnitOfWork
│   ├── Seeds/           başlangıç verisi (Admin, User)
│   └── Migrations/      EF Core üretir
├── HukukRag.Service     (Class Library)  → DataAccess (+ Core)
│   ├── Services/        AuthService, DocumentService, ChatService
│   ├── Validations/     FluentValidation kuralları
│   ├── Mappings/        Entity ↔ DTO dönüşümleri (extension metotlar)
│   ├── Exceptions/      NotFoundException, ClientSideException …
│   ├── Security/        JwtTokenService, şifre hash
│   └── Rag/             RagClient (Python servisine HttpClient)
└── HukukRag.Api         (ASP.NET Core Web API) → Service (+ Core)
    ├── Controllers/     Auth, Documents, Chat
    ├── Hubs/            RagHub (SignalR)
    ├── Middlewares/     global hata yakalama
    └── Extensions/      servis kayıtları (DI)
```

Bağımlılık zinciri: **Api → Service → DataAccess → Core**. Core hiçbir projeye bağlı değildir; arayüzler Core'da, somut sınıflar DataAccess ve Service'tedir.

**NuGet paketleri (kurulu):**

| Proje | Paket | Ne için |
|---|---|---|
| Core | — | Saf C#, paket yok |
| DataAccess | `Microsoft.EntityFrameworkCore.SqlServer` 10.0.16 | EF Core + SQL Server |
| Service | `FluentValidation`, `FluentValidation.DependencyInjectionExtensions` 12.2.0 | DTO doğrulama |
| Service | `BCrypt.Net-Next` 4.2.1 | Şifre hash |
| Service | `System.IdentityModel.Tokens.Jwt` 8.25.0 | JWT üretme |
| Service | `Microsoft.Bcl.Cryptography` 10.0.16 | JWT paketinin getirdiği açıklı 10.0.2 sürümünü ezer (GHSA-jhxf-6qff-p2jg) |
| Service | `Microsoft.Extensions.Http.Resilience` 10.11.1 | Python servisine yeniden deneme/zaman aşımı |
| Api | `Microsoft.EntityFrameworkCore.Tools` 10.0.16 | PMC'de `Add-Migration`, `Update-Database` (Design'ı da getirir) |
| Api | `Microsoft.AspNetCore.Authentication.JwtBearer` 10.0.16 | JWT doğrulama |
| Api | `Scalar.AspNetCore` 3.5.2 | API test arayüzü: `/scalar` |
| Api | `Serilog.AspNetCore` | Loglama (opsiyonel, henüz kurulmadı) |

Bilinçli olarak eklenmeyenler: **AutoMapper ve MediatR** (ikisi de artık ticari lisanslı; eşleme elle veya extension metotlarıyla yapılır), **ASP.NET Identity** (bu proje için fazla ağır; `User` + BCrypt + JWT yeterli). SignalR ASP.NET Core'un içinde gelir, paket gerekmez.

**Yapılacaklar:**
- [x] Yukarıdaki 4 projeli solution, proje referansları ve paketler
- [ ] Enum'lar, ilişkiler, indeksler (ör. `Message.ChatSessionId`, `Document.Status`)
- [ ] İlk migration + SQL Server'a uygulama, seed: 1 Admin + 1 User
- [ ] `rag-service/app/models.py`: `Chunk`, `AskRequest`, `AskResponse`, `SourceDto` (C# DTO'larıyla aynı alan adları)
- [ ] `docs/er-diyagrami.png` — tezde doğrudan kullanılır

**Bitti sayılır:** Migration çalışıyor, tablolar SSMS'te görünüyor, Python ve C# taraflarında aynı sözleşme (alan adları) tanımlı.

### Aşama 2 — Belge İşleme / Chunking (2.–3. hafta)
- [ ] PDF metin çıkarma: `pymupdf` (fitz) — sayfa altbilgisi ve sayfa numarası temizliği
- [ ] Türkçe karakter ve satır sonu normalizasyonu (Unicode NFC, tire ile bölünmüş kelimeler)
- [ ] Yapısal chunker: `BÖLÜM` → `Madde N` → `Geçici Madde N` → tablo (Ceza Cetveli) → imza bloğu
- [ ] Uzun maddeler için fıkra bazlı alt bölme (başlık her alt parçaya eklenir)
- [ ] Her chunk'ın meta verisi: `document_id`, `belge_adi`, `bolum`, `madde_no`, `madde_baslik`, `chunk_type`, `sayfa`
- [ ] Birim testleri: örnek PDF'ten beklenen madde sayısı, Türkçe karakterlerin bozulmadığı

**Bitti sayılır:** `python -m app.ingest data/raw/x.pdf` → doğru ve temiz chunk listesi (JSON).

### Aşama 3 — Embedding ve Vektör Deposu (4. hafta)
- [ ] Embedder soyutlaması (Ollama; ileride değiştirilebilir)
- [ ] Qdrant koleksiyonu: dense vektör + `document_id` / `madde_no` payload indeksleri
- [ ] **Deterministik ID** (`uuid5(document_id + madde_no + parça)`) → tekrar yüklemede kopya oluşmaz
- [ ] Toplu (batch) embedding + yeniden deneme (retry)
- [ ] Belge silme = `document_id` filtresiyle silme

**Bitti sayılır:** Bir PDF yüklenip silinebiliyor, tekrar yükleme kopya üretmiyor.

### Aşama 4 — Arama Kalitesi (5. hafta)
- [ ] Temel: dense top-k arama
- [ ] **Hibrit arama:** BM25/sparse vektör + dense (Qdrant hybrid query, RRF birleştirme) — "Madde 23" gibi tam eşleşmelerde büyük fark yaratır
- [ ] "Madde N" sorgularında doğrudan payload filtresi (kural tabanlı kısa yol)
- [ ] (Opsiyonel) Reranker: `bge-reranker-v2-m3` gibi çok dilli bir cross-encoder
- [ ] Belge bazlı filtreleme (kullanıcı hangi sözleşmeleri seçtiyse)

### Aşama 5 — Cevap Üretimi (6. hafta)
- [ ] Sistem promptu: "Yalnızca verilen bağlamdan cevap ver, her iddiaya `[Madde N]` kaynağı ekle, bağlamda yoksa 'Belgede bu konuda hüküm bulunamadı' de"
- [ ] Bağlam düşük skorluysa LLM'e gitmeden "bulunamadı" cevabı
- [ ] Streaming cevap (SSE)
- [ ] Cevapla birlikte kaynak chunk'ları döndür (frontend'de tıklanabilir alıntı)
- [ ] Endpoint'ler: `POST /ask`, `POST /ask/stream`, `POST /documents`, `GET /documents`, `DELETE /documents/{id}`, `GET /health`

**Bitti sayılır:** Swagger'dan soru sorulup kaynaklı, akışlı cevap alınabiliyor.

### Aşama 6 — Değerlendirme (7. hafta) ⭐ Tez için kritik
- [ ] `data/eval/qa.json`: en az 50–100 soru; her biri için doğru cevap ve doğru madde numarası
  - Soru tipleri: doğrudan (izin kaç gün?), madde sorgusu, çok maddeli, belgede olmayan (tuzak)
- [ ] Retrieval metrikleri: **Hit@k, Recall@k, MRR**
- [ ] Cevap metrikleri: doğruluk (LLM-as-judge veya elle), **kaynak doğruluğu**, "bulunamadı" doğru tespiti, ortalama gecikme
- [ ] Deney tablosu: chunk stratejisi × arama yöntemi (dense / hibrit / +rerank) × embedding (`qwen3-embedding:0.6b` / `bge-m3`) × LLM (`qwen3.5:4b` / `gemma4:e4b`)
- [ ] Sonuçlar `docs/results/` altına CSV + grafik

**Bitti sayılır:** Tek komutla (`python -m eval.run_eval`) karşılaştırma tablosu üretiliyor.

### Aşama 7 — ASP.NET Core API (8.–9. hafta)
- [ ] Aşama 1'de kurulan katmanlar üzerine servisler (Service) ve controller'lar (Api)
- [ ] JWT kimlik doğrulama, roller (Admin: belge yükler/siler, Kullanıcı: soru sorar)
- [ ] Sohbet oturumu ve mesaj endpoint'leri (`Message` + `MessageSource` kaydı)
- [ ] Python servisine `HttpClient` ile proxy; token akışını **SignalR** ile frontend'e aktar
- [ ] Yükleme arka planda işlenir; durum: `İşleniyor → Hazır / Hata`

### Aşama 8 — Angular Frontend (9.–10. hafta)
Eski `RagApiFronted` bileşen listesini referans al:
- [ ] Login, auth guard, role guard, HTTP interceptor
- [ ] Shell + sidebar (sohbet geçmişi), welcome ekranı
- [ ] Chat penceresi: akışlı cevap, markdown, **kaynak kartları** (madde no + alıntı + belge adı)
- [ ] Belge listesi + yükleme (Admin), sohbet için belge seçimi
- [ ] Hata/bağlantı durumları, mobil uyumlu görünüm

### Aşama 9 — Bütünleştirme, Test, Dağıtım (11. hafta)
- [ ] Uçtan uca senaryo testi (yükle → sor → kaynaklı cevap → geçmişte görün)
- [ ] (Opsiyonel) Dağıtım için Dockerfile + `docker-compose.yml` — sadece sunucuya taşınacaksa
- [ ] README: kurulum, `.env`, örnek ekran görüntüleri
- [ ] (Opsiyonel) GitHub Actions: Python testleri + `dotnet build` + `ng build`

### Aşama 10 — Tez ve Sunum (12. hafta, ama baştan itibaren not tut)
- [ ] `bu-tez-sablonu-turkce-2026.pdf` şablonuna göre bölümler:
  Giriş → Literatür (RAG, embedding, hibrit arama, hukuk alanında NLP) → Sistem Tasarımı →
  Uygulama → **Deneyler ve Sonuçlar** (Aşama 6 tabloları) → Sonuç ve Gelecek Çalışmalar
- [ ] Mimari ve veri akışı diyagramları (`docs/`)
- [ ] Demo videosu + güncellenmiş sunum
- [ ] Her aşama sonunda `docs/notlar.md`'ye kısa not: ne denendi, ne çıktı

---

## 4. Çalışma Kuralları
- Her aşama ayrı bir git dalında, bitince `main`'e birleştir; küçük ve sık commit.
- Anahtar/şifre **asla** koda yazılmaz → `.env` + `config.py`.
- Önce çalışan en basit sürüm (dense arama + basit prompt), sonra ölçerek iyileştir.
- Her iyileştirmeden sonra değerlendirme setini tekrar çalıştır; sayılar düşüyorsa geri al.

## 5. Kilometre Taşları

| Hafta | Kilometre taşı | Demo edilebilir çıktı |
|---|---|---|
| 1 | Altyapı | Ollama + Qdrant + SSMS bağlantısı |
| 2 | Veri modeli | Migration + ER diyagramı |
| 3 | Chunking | Temiz madde JSON'u |
| 6 | RAG servisi | Swagger'dan kaynaklı cevap |
| 7 | Değerlendirme | Karşılaştırma tablosu |
| 10 | Tam uygulama | Web arayüzünden uçtan uca kullanım |
| 12 | Teslim | Tez + sunum + demo |
