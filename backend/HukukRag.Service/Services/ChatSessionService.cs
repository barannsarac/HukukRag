using HukukRag.Core.DTOs;
using HukukRag.Core.Entities;
using HukukRag.DataAccess.Repositories;
using HukukRag.DataAccess.UnitOfWorks;
using HukukRag.Service.Interfaces;
using HukukRag.Service.Mappings;
using HukukRag.Service.Responses;
using Microsoft.EntityFrameworkCore;

namespace HukukRag.Service.Services
{
    public class ChatSessionService : IChatSessionService
    {
        private readonly IGenericRepository<ChatSession> _chatSessionRepository;
        private readonly IUnitOfWork _unitOfWork;

        public ChatSessionService(
            IGenericRepository<ChatSession> chatSessionRepository,
            IUnitOfWork unitOfWork)
        {
            _chatSessionRepository = chatSessionRepository;
            _unitOfWork = unitOfWork;
        }

        // Son kullanılan sohbet en üstte
        public async Task<IResponse<IEnumerable<ChatSessionDto>>> ListByUser(Guid userId)
        {
            var sessions = await _chatSessionRepository.GetAll()
                .AsNoTracking()
                .Where(x => x.UserId == userId)
                .OrderByDescending(x => x.UpdatedAt ?? x.CreatedAt)
                .ToListAsync();

            return ResponseGeneric<IEnumerable<ChatSessionDto>>.Success(sessions.Select(x => x.ToDto()).ToList());
        }

        public async Task<IResponse<ChatSessionDto>> GetById(Guid id, Guid userId)
        {
            var session = await FindOwned(id, userId);
            if (session == null)
                return ResponseGeneric<ChatSessionDto>.Error("Sohbet bulunamadı");

            return ResponseGeneric<ChatSessionDto>.Success(session.ToDto());
        }

        public async Task<IResponse<ChatSessionDto>> Create(Guid userId, CreateChatSessionRequest request)
        {
            var session = new ChatSession
            {
                UserId = userId,
                Title = string.IsNullOrWhiteSpace(request.Title) ? "Yeni sohbet" : request.Title.Trim()
            };
            _chatSessionRepository.Create(session);
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<ChatSessionDto>.Success(session.ToDto(), "Sohbet oluşturuldu");
        }

        public async Task<IResponse<ChatSessionDto>> Update(Guid id, Guid userId, UpdateChatSessionRequest request)
        {
            if (string.IsNullOrWhiteSpace(request.Title))
                return ResponseGeneric<ChatSessionDto>.Error("Başlık boş olamaz");

            var session = await FindOwned(id, userId);
            if (session == null)
                return ResponseGeneric<ChatSessionDto>.Error("Sohbet bulunamadı");

            session.Title = request.Title.Trim();
            _chatSessionRepository.Update(session);
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<ChatSessionDto>.Success(session.ToDto(), "Sohbet güncellendi");
        }

        // Mesajları ve doküman bağlantılarını veritabanı cascade ile siler
        public async Task<IResponse<bool>> Delete(Guid id, Guid userId)
        {
            var session = await FindOwned(id, userId);
            if (session == null)
                return ResponseGeneric<bool>.Error("Sohbet bulunamadı");

            _chatSessionRepository.Delete(session);
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<bool>.Success(true, "Sohbet silindi");
        }

        // Sohbet yoksa da başkasınınsa da null döner: başkasının sohbetinin var olduğu belli edilmez
        private Task<ChatSession?> FindOwned(Guid id, Guid userId) =>
            _chatSessionRepository.GetAll()
                .FirstOrDefaultAsync(x => x.Id == id && x.UserId == userId);
    }
}
