using System.Net.Mail;
using System.Text;
using HukukRag.Core.DTOs;
using HukukRag.Core.Entities;
using HukukRag.DataAccess.Repositories;
using HukukRag.DataAccess.UnitOfWorks;
using HukukRag.Service.Interfaces;
using HukukRag.Service.Mappings;
using HukukRag.Service.Responses;
using HukukRag.Service.Security;
using Microsoft.EntityFrameworkCore;

namespace HukukRag.Service.Services
{
    public class AuthService : IAuthService
    {
        private readonly IGenericRepository<User> _userRepository;
        private readonly IUnitOfWork _unitOfWork;
        private readonly JwtTokenService _tokenService;

        public AuthService(
            IGenericRepository<User> userRepository,
            IUnitOfWork unitOfWork,
            JwtTokenService tokenService)
        {
            _userRepository = userRepository;
            _unitOfWork = unitOfWork;
            _tokenService = tokenService;
        }

        public async Task<IResponse<UserDto>> Register(RegisterRequest request)
        {
            // 1) Bilgiler geçerli mi?
            var email = NormalizeEmail(request.Email);
            if (email.Length > 256 || !IsValidEmail(email))
                return ResponseGeneric<UserDto>.Error("Geçerli bir e-posta girin");

            if (string.IsNullOrWhiteSpace(request.FullName))
                return ResponseGeneric<UserDto>.Error("Ad soyad boş olamaz");

            // BCrypt şifrenin yalnızca ilk 72 baytını kullanır; fazlası sessizce yok sayılmasın
            if (string.IsNullOrWhiteSpace(request.Password)
                || request.Password.Length < 8
                || Encoding.UTF8.GetByteCount(request.Password) > 72)
                return ResponseGeneric<UserDto>.Error("Şifre en az 8 karakter, en fazla 72 bayt olmalı");

            // 2) E-posta kullanılıyor mu?
            if (await _userRepository.GetAll().AnyAsync(x => x.Email == email))
                return ResponseGeneric<UserDto>.Error("Bu e-posta zaten kayıtlı");

            // 3) Şifreyi hash'leyip kaydet (Role varsayılan olarak User)
            var user = new User
            {
                Email = email,
                FullName = request.FullName.Trim(),
                PasswordHash = BCrypt.Net.BCrypt.HashPassword(request.Password)
            };
            _userRepository.Create(user);
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<UserDto>.Success(user.ToDto(), "Kayıt başarılı");
        }

        public async Task<IResponse<AuthResponse>> Login(LoginRequest request)
        {
            var email = NormalizeEmail(request.Email);
            var user = await _userRepository.GetAll().FirstOrDefaultAsync(x => x.Email == email);

            // İki durumda da aynı mesaj: hangi e-postaların kayıtlı olduğu belli olmasın
            if (user == null || !BCrypt.Net.BCrypt.Verify(request.Password ?? "", user.PasswordHash))
                return ResponseGeneric<AuthResponse>.Error("E-posta veya şifre hatalı");

            var (token, expiresAt) = _tokenService.Create(user);
            return ResponseGeneric<AuthResponse>.Success(new AuthResponse(token, expiresAt, user.ToDto()), "Giriş başarılı");
        }

        // "Ali@Mail.com " ile "ali@mail.com" aynı hesap sayılsın
        private static string NormalizeEmail(string? email) =>
            (email ?? "").Trim().ToLowerInvariant();

        // MailAddress "Ali <ali@mail.com>" yazımını da kabul eder; eşitlik kontrolü bunu eler
        private static bool IsValidEmail(string email) =>
            MailAddress.TryCreate(email, out var parsed) && parsed.Address == email;
    }
}
