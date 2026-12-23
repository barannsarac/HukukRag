namespace HukukRag.Core.DTOs
{
    // Dışarıya dönen
    public record ChatSessionDto(Guid Id, string Title, DateTime CreatedAt, DateTime? UpdatedAt);

    // Dışarıdan gelen. UserId bilerek yok: servise ayrı parametre olarak verilir (JWT'den okunacak).
    public record CreateChatSessionRequest(string? Title);
    public record UpdateChatSessionRequest(string Title);
}
