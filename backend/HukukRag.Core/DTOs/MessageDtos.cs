using HukukRag.Core.Enums;

namespace HukukRag.Core.DTOs
{
    public record MessageDto(
        Guid Id,
        MessageRole Role,
        string Content,
        string? ModelName,
        int? LatencyMs,
        DateTime CreatedAt,
        IReadOnlyList<MessageSourceDto> Sources,
        FeedbackDto? Feedback);

    // Arayüzdeki kaynak kartı
    public record MessageSourceDto(
        Guid DocumentId,
        string DocumentTitle,
        Guid ChunkId,
        ChunkType ChunkType,
        int? MaddeNo,
        string MaddeBaslik,
        int? Sayfa,
        string Excerpt,
        double Score);

    public record AskQuestionRequest(string Question);
}
