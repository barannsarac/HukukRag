using HukukRag.Core.Enums;

namespace HukukRag.Core.Entities
{
    // Yüklenen sözleşme (PDF). Id, Qdrant'taki chunk'ların document_id alanıyla aynıdır.
    public class Document : BaseEntity
    {
        public string Title { get; set; } = null!;          // Örn. "SHGM 2. Dönem TİS"
        public string FileName { get; set; } = null!;       // Orijinal dosya adı
        public DocumentType DocumentType { get; set; } = DocumentType.Tis;
        public DocumentStatus Status { get; set; } = DocumentStatus.Processing;
        public int? PageCount { get; set; }                 // İşlendikten sonra dolar
        public int? ChunkCount { get; set; }                // Qdrant'a yüklenen parça sayısı
        public string? ErrorMessage { get; set; }           // Status = Failed ise sebebi

        // Silinen belge pasife alınır; eski cevapların kaynakları korunur
        public bool IsActive { get; set; } = true;

        // Boş geçilebilir: EF Core bu ilişkide Cascade kullanmaz. Böylece SQL Server'ın
        // "multiple cascade paths" hatası oluşmaz (kullanıcı silinince belgeleri silinmez).
        public Guid? UploadedById { get; set; }
        public User? UploadedBy { get; set; }

        public ICollection<ChatSessionDocument> ChatSessionDocuments { get; set; } = new List<ChatSessionDocument>();
        public ICollection<MessageSource> MessageSources { get; set; } = new List<MessageSource>();
    }
}
