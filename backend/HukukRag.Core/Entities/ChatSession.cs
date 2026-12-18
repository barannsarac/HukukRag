namespace HukukRag.Core.Entities
{
    // Bir sohbet. Kullanıcı sohbette hangi belgeler üzerinden soru soracağını seçer.
    public class ChatSession : BaseEntity
    {
        public string Title { get; set; } = null!;

        public Guid UserId { get; set; }
        public User User { get; set; } = null!;

        public ICollection<Message> Messages { get; set; } = new List<Message>();
        public ICollection<ChatSessionDocument> ChatSessionDocuments { get; set; } = new List<ChatSessionDocument>();
    }
}
