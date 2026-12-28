using System.Text;
using HukukRag.Service.Security;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.IdentityModel.Tokens;

namespace HukukRag.Api.Extensions
{
    public static class JwtExtensions
    {
        // Token üretimi (JwtTokenService) ve doğrulaması aynı ayarları kullanır
        public static IServiceCollection AddJwtAuthentication(this IServiceCollection services, IConfiguration configuration)
        {
            var settings = configuration.GetSection("Jwt").Get<JwtSettings>();
            if (settings == null || Encoding.UTF8.GetByteCount(settings.Key ?? "") < 32)
                throw new InvalidOperationException(
                    "Jwt:Key eksik veya çok kısa (en az 32 bayt). Anahtarı 'dotnet user-secrets set \"Jwt:Key\" ...' ile ekleyin.");

            services.AddSingleton(settings);
            services.AddSingleton<JwtTokenService>();

            services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
                .AddJwtBearer(options =>
                {
                    // İmza ve süre kontrolü varsayılan olarak açıktır
                    options.TokenValidationParameters = new TokenValidationParameters
                    {
                        ValidIssuer = settings.Issuer,
                        ValidAudience = settings.Audience,
                        IssuerSigningKey = new SymmetricSecurityKey(Encoding.UTF8.GetBytes(settings.Key!))
                    };
                });
            services.AddAuthorization();

            return services;
        }
    }
}
