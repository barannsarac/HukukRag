using HukukRag.Core.DTOs;

namespace HukukRag.Service.Interfaces
{
    public interface IAuthService
    {
        // Yeni hesap açar. Rol her zaman User'dır.
        Task<IResponse<UserDto>> Register(RegisterRequest request);

        // Bilgiler doğruysa JWT döndürür
        Task<IResponse<AuthResponse>> Login(LoginRequest request);
    }
}
