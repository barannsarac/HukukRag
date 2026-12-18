namespace HukukRag.Core.Entities
{
    // Tüm entity'lerin ortak alanları. abstract: tek başına nesnesi oluşturulamaz, sadece miras alınır.
    public abstract class BaseEntity
    {
        public Guid Id { get; set; } = Guid.NewGuid();
        public DateTime CreatedAt { get; set; } = DateTime.UtcNow;
        public DateTime? UpdatedAt { get; set; }
    }
}
