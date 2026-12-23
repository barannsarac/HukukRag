using HukukRag.Core.Enums;

namespace HukukRag.Core.Entities
{
    // Bir cevabın dayandığı madde. Arayüzdeki kaynak kartları buradan beslenir.
    public class MessageSource : BaseEntity
    {
        public Guid ChunkId { get; set; }                   // Qdrant'taki point Id
        public ChunkType ChunkType { get; set; } = ChunkType.Madde;
        public int? MaddeNo { get; set; }                   // Tablo / imza bloğunda boş olabilir
        public string MaddeBaslik { get; set; } = null!;
        public int? Sayfa { get; set; }                     // Kaynak kartında "s. 12" göstermek için
        public string Excerpt { get; set; } = null!;        // Alıntılanan metin
        public double Score { get; set; }                   // Benzerlik skoru

        public Guid MessageId { get; set; }
        public Message Message { get; set; } = null!;

        public Guid DocumentId { get; set; }
        public Document Document { get; set; } = null!;
    }
}
