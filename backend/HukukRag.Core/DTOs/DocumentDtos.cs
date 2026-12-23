using HukukRag.Core.Enums;

namespace HukukRag.Core.DTOs
{
    public record DocumentDto(
        Guid Id,
        string Title,
        string FileName,
        DocumentType DocumentType,
        DocumentStatus Status,
        int? PageCount,
        int? ChunkCount,
        string? ErrorMessage,
        DateTime CreatedAt);

    // Title boşsa dosya adı kullanılır
    public record UploadDocumentRequest(string? Title, DocumentType DocumentType);
}
