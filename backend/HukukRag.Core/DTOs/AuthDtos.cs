using System;
using System.Collections.Generic;
using System.Text;

namespace HukukRag.Core.DTOs
{
    // Role yok: herkes User olarak kaydolur, kimse kendini Admin yapamaz
    public record RegisterRequest(string Email, string Password, string FullName);
    public record LoginRequest(string Email, string Password);
    public record AuthResponse(string Token, DateTime ExpiresAt, UserDto User);
}
