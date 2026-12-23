namespace HukukRag.Core.DTOs
{
    public record FeedbackDto(Guid Id, Guid MessageId, bool IsHelpful, string? Comment);

    public record SaveFeedbackRequest(bool IsHelpful, string? Comment);
}
