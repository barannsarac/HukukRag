using HukukRag.Core.Enums;

namespace HukukRag.Core.DTOs
{
    // C# API ile Python RAG servisi arasındaki sözleşme (POST /ask).

    // History: takip sorularını ("peki ya memurlar için?") anlayabilmek için son mesajlar
    public record RagAskRequest(
        string Question,
        IReadOnlyList<Guid> DocumentIds,
        IReadOnlyList<RagHistoryItem> History);

    public record RagHistoryItem(MessageRole Role, string Content);

    public record RagAskResponse(
        string Answer,
        string ModelName,
        IReadOnlyList<RagSource> Sources);

    public record RagSource(
        Guid ChunkId,
        Guid DocumentId,
        ChunkType ChunkType,
        int? MaddeNo,
        string MaddeBaslik,
        int? Sayfa,
        string Excerpt,
        double Score);
}
