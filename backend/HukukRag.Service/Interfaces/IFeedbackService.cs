using HukukRag.Core.DTOs;

namespace HukukRag.Service.Interfaces
{
    public interface IFeedbackService
    {
        // Mesaja geri bildirim yoksa ekler, varsa günceller
        Task<IResponse<FeedbackDto>> Save(Guid messageId, Guid userId, SaveFeedbackRequest request);
    }
}
