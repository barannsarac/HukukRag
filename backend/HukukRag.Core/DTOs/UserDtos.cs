using HukukRag.Core.Enums;

namespace HukukRag.Core.DTOs
{
    // PasswordHash bilerek yok: şifre hash'i asla dışarı dönmez
    public record UserDto(Guid Id, string Email, string FullName, UserRole Role, DateTime CreatedAt);
}
