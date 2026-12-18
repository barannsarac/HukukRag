namespace HukukRag.Core.Entities
{
    // "Bu cevap faydalı mıydı?" geri bildirimi. Her asistan mesajına en fazla bir tane.
    public class Feedback : BaseEntity
    {
        public bool IsHelpful { get; set; }
        public string? Comment { get; set; }

        public Guid MessageId { get; set; }
        public Message Message { get; set; } = null!;
    }
}
