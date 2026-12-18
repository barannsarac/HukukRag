using HukukRag.Core.Enums;

namespace HukukRag.Core.Entities
{
    // Sohbetteki tek bir soru (User) ya da cevap (Assistant).
    public class Message : BaseEntity
    {
        public MessageRole Role { get; set; }
        public string Content { get; set; } = null!;
        public string? ModelName { get; set; }   // Cevabı üreten model, örn. "qwen3.5:4b"
        public int? LatencyMs { get; set; }      // Cevap süresi (tezdeki ölçümler için)

        public Guid ChatSessionId { get; set; }
        public ChatSession ChatSession { get; set; } = null!;

        public ICollection<MessageSource> Sources { get; set; } = new List<MessageSource>();
        public Feedback? Feedback { get; set; }  // Bire-bir, opsiyonel
    }
}
