using HukukRag.Core.Entities;

namespace HukukRag.Service.Interfaces
{
    public interface IChatSessionService
    {
        Task<IResponse<IEnumerable<ChatSession>>> ListAll();
        Task<IResponse<ChatSession>> GetById(Guid id);
        Task<IResponse<ChatSession>> Create(ChatSession chatSession);
        Task<IResponse<ChatSession>> Update(ChatSession chatSession);
        Task<IResponse<ChatSession>> Delete(Guid id);
    }
}
