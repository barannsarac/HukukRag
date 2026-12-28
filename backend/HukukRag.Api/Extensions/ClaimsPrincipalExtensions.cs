using System.Security.Claims;

namespace HukukRag.Api.Extensions
{
    public static class ClaimsPrincipalExtensions
    {
        // Token'daki kullanıcı Id'si. Yalnızca [Authorize] olan uç noktalarda kullanılır.
        public static Guid GetUserId(this ClaimsPrincipal user) =>
            Guid.Parse(user.FindFirstValue(ClaimTypes.NameIdentifier)!);
    }
}
