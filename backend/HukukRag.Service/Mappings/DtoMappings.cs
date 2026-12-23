using HukukRag.Core.DTOs;
using HukukRag.Core.Entities;

namespace HukukRag.Service.Mappings
{
    // Entity -> DTO dönüşümleri
    public static class DtoMappings
    {
        public static ChatSessionDto ToDto(this ChatSession x) =>
            new(x.Id, x.Title, x.CreatedAt, x.UpdatedAt);

        public static DocumentDto ToDto(this Document x) =>
            new(x.Id, x.Title, x.FileName, x.DocumentType, x.Status, x.PageCount, x.ChunkCount, x.ErrorMessage, x.CreatedAt);

        public static UserDto ToDto(this User x) =>
            new(x.Id, x.Email, x.FullName, x.Role, x.CreatedAt);

        public static FeedbackDto ToDto(this Feedback x) =>
            new(x.Id, x.MessageId, x.IsHelpful, x.Comment);

        // Document yüklenmiş olmalı (Include)
        public static MessageSourceDto ToDto(this MessageSource x) =>
            new(x.DocumentId, x.Document.Title, x.ChunkId, x.ChunkType, x.MaddeNo, x.MaddeBaslik, x.Sayfa, x.Excerpt, x.Score);

        // Sources ve Feedback yüklenmiş olmalı (Include)
        public static MessageDto ToDto(this Message x) =>
            new(x.Id, x.Role, x.Content, x.ModelName, x.LatencyMs, x.CreatedAt,
                x.Sources.OrderByDescending(s => s.Score).Select(s => s.ToDto()).ToList(),
                x.Feedback?.ToDto());
    }
}
