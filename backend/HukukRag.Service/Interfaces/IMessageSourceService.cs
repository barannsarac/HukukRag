using HukukRag.Core.Entities;

namespace HukukRag.Service.Interfaces
{
    public interface IMessageSourceService
    {
        Task<IResponse<IEnumerable<MessageSource>>> ListAll();
        Task<IResponse<MessageSource>> GetById(Guid id);
        Task<IResponse<MessageSource>> Create(MessageSource messageSource);
        Task<IResponse<MessageSource>> Update(MessageSource messageSource);
        Task<IResponse<MessageSource>> Delete(Guid id);
    }
}
