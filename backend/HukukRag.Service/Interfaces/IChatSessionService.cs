using HukukRag.Core.DTOs;

namespace HukukRag.Service.Interfaces
{
    // userId: işlemi yapan kullanıcı. Kullanıcı yalnızca kendi sohbetlerine erişebilir.
    public interface IChatSessionService
    {
        Task<IResponse<IEnumerable<ChatSessionDto>>> ListByUser(Guid userId);
        Task<IResponse<ChatSessionDto>> GetById(Guid id, Guid userId);
        Task<IResponse<ChatSessionDto>> Create(Guid userId, CreateChatSessionRequest request);
        Task<IResponse<ChatSessionDto>> Update(Guid id, Guid userId, UpdateChatSessionRequest request);
        Task<IResponse<bool>> Delete(Guid id, Guid userId);
    }
}
