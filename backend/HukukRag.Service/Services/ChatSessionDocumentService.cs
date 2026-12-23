using HukukRag.Core.DTOs;
using HukukRag.Core.Entities;
using HukukRag.Core.Enums;
using HukukRag.DataAccess.Repositories;
using HukukRag.DataAccess.UnitOfWorks;
using HukukRag.Service.Interfaces;
using HukukRag.Service.Mappings;
using HukukRag.Service.Responses;
using Microsoft.EntityFrameworkCore;

namespace HukukRag.Service.Services
{
    public class ChatSessionDocumentService : IChatSessionDocumentService
    {
        // DI ile 3 repository + UnitOfWork alınıyor
        private readonly IGenericRepository<ChatSessionDocument> _chatSessionDocumentRepository;
        private readonly IGenericRepository<ChatSession> _chatSessionRepository;
        private readonly IGenericRepository<Document> _documentRepository;
        private readonly IUnitOfWork _unitOfWork;

        public ChatSessionDocumentService(
            IGenericRepository<ChatSessionDocument> chatSessionDocumentRepository,
            IGenericRepository<ChatSession> chatSessionRepository,
            IGenericRepository<Document> documentRepository,
            IUnitOfWork unitOfWork)
        {
            _chatSessionDocumentRepository = chatSessionDocumentRepository;
            _chatSessionRepository = chatSessionRepository;
            _documentRepository = documentRepository;
            _unitOfWork = unitOfWork;
        }

        // Sohbetin dokümanlarını getirir (pasife alınanlar hariç)
        public async Task<IResponse<IEnumerable<DocumentDto>>> GetDocumentsBySession(Guid sessionId, Guid userId)
        {
            if (!await IsOwner(sessionId, userId))
                return ResponseGeneric<IEnumerable<DocumentDto>>.Error("Sohbet bulunamadı");

            var documents = await _chatSessionDocumentRepository.GetAll()
                .AsNoTracking()
                .Where(x => x.ChatSessionId == sessionId && x.Document.IsActive)
                .Select(x => x.Document)
                .OrderBy(x => x.Title)
                .ToListAsync();

            return ResponseGeneric<IEnumerable<DocumentDto>>.Success(documents.Select(x => x.ToDto()).ToList());
        }

        // Sohbete doküman ekler
        public async Task<IResponse<DocumentDto>> AddDocumentToSession(Guid sessionId, Guid userId, Guid documentId)
        {
            // 1) Sohbet var mı ve bu kullanıcının mı?
            if (!await IsOwner(sessionId, userId))
                return ResponseGeneric<DocumentDto>.Error("Sohbet bulunamadı");

            // 2) Doküman var mı ve hazır mı?
            var document = await _documentRepository.GetById(documentId);
            if (document == null || !document.IsActive)
                return ResponseGeneric<DocumentDto>.Error("Doküman bulunamadı");

            if (document.Status == DocumentStatus.Failed)
                return ResponseGeneric<DocumentDto>.Error("Doküman işlenemediği için eklenemez");

            if (document.Status != DocumentStatus.Ready)
                return ResponseGeneric<DocumentDto>.Error("Doküman henüz işlenmedi");

            // 3) Zaten ekli mi?
            var exists = await _chatSessionDocumentRepository.GetAll()
                .AnyAsync(x => x.ChatSessionId == sessionId && x.DocumentId == documentId);
            if (exists)
                return ResponseGeneric<DocumentDto>.Error("Doküman zaten bu sohbette");

            // 4) Ekle ve kaydet
            _chatSessionDocumentRepository.Create(new ChatSessionDocument
            {
                ChatSessionId = sessionId,
                DocumentId = documentId
            });
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<DocumentDto>.Success(document.ToDto(), "Doküman sohbete eklendi");
        }

        // Sohbetten dokümanı çıkarır
        public async Task<IResponse<bool>> RemoveDocumentFromSession(Guid sessionId, Guid userId, Guid documentId)
        {
            if (!await IsOwner(sessionId, userId))
                return ResponseGeneric<bool>.Error("Sohbet bulunamadı");

            var link = await _chatSessionDocumentRepository.GetAll()
                .FirstOrDefaultAsync(x => x.ChatSessionId == sessionId && x.DocumentId == documentId);
            if (link == null)
                return ResponseGeneric<bool>.Error("Doküman bu sohbette değil");

            _chatSessionDocumentRepository.Delete(link);
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<bool>.Success(true, "Doküman sohbetten çıkarıldı");
        }

        private Task<bool> IsOwner(Guid sessionId, Guid userId) =>
            _chatSessionRepository.GetAll().AnyAsync(x => x.Id == sessionId && x.UserId == userId);
    }
}
