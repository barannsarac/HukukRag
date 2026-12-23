using HukukRag.Core.DTOs;

namespace HukukRag.Service.Interfaces
{
    // Kayıt ve giriş işlemleri AuthService'te olacak
    public interface IUserService
    {
        Task<IResponse<IEnumerable<UserDto>>> ListAll();
        Task<IResponse<UserDto>> GetById(Guid id);
    }
}
