using HukukRag.Core.Entities;

namespace HukukRag.Service.Interfaces
{
    public interface IUserService
    {
        Task<IResponse<IEnumerable<User>>> ListAll();
        Task<IResponse<User>> GetById(Guid id);
        Task<IResponse<User>> Create(User user);
        Task<IResponse<User>> Update(User user);
        Task<IResponse<User>> Delete(Guid id);
    }
}
