namespace HukukRag.Core.Entities
{
    // ChatSession <-> Document çoka-çok ara tablosu: sohbette hangi belgelerin seçili olduğu.
    // BaseEntity'den türer, böylece kendi Id'si olur ve EF Core birincil anahtarı kendisi bulur.
    public class ChatSessionDocument : BaseEntity
    {
        public Guid ChatSessionId { get; set; }
        public ChatSession ChatSession { get; set; } = null!;

        public Guid DocumentId { get; set; }
        public Document Document { get; set; } = null!;
    }
}
