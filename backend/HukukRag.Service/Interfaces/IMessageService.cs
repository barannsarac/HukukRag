using HukukRag.Core.Entities;

namespace HukukRag.Service.Interfaces
{
    public interface IMessageService
    {
        Task<IResponse<IEnumerable<Message>>> ListAll();
        Task<IResponse<Message>> GetById(Guid id);
        Task<IResponse<Message>> Create(Message message);
        Task<IResponse<Message>> Update(Message message);
        Task<IResponse<Message>> Delete(Guid id);
    }
}
