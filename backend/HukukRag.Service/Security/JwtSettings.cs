using System;
using System.Collections.Generic;
using System.Text;

namespace HukukRag.Service.Security
{
    public class JwtSettings
    {
        public string Key { get; set; } = null!;       // Gizli, user-secrets'tan gelir
        public string Issuer { get; set; } = null!;    // Token'ı üreten
        public string Audience { get; set; } = null!;  // Token'ı kullanacak olan
        public int ExpiresMinutes { get; set; } = 120;
    }
}
