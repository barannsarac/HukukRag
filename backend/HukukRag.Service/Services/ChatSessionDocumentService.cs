using HukukRag.Core.Entities;
using HukukRag.Core.Enums;
using HukukRag.DataAccess.Repositories;
using HukukRag.DataAccess.UnitOfWorks;
using HukukRag.Service.Interfaces;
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

        // Sohbetin dokümanlarını getirir
        public async Task<IResponse<IEnumerable<Document>>> GetDocumentsBySession(Guid sessionId)
        {
            var session = await _chatSessionRepository.GetById(sessionId);
            if (session == null)
                return ResponseGeneric<IEnumerable<Document>>.Error("Sohbet bulunamadı");

            var documents = await _chatSessionDocumentRepository.GetAll()
                .Where(x => x.ChatSessionId == sessionId)
                .Select(x => x.Document)
                .ToListAsync();

            return ResponseGeneric<IEnumerable<Document>>.Success(documents);
        }

        // Sohbete doküman ekler
        public async Task<IResponse<ChatSessionDocument>> AddDocumentToSession(Guid sessionId, Guid documentId)
        {
            // 1) Sohbet var mı?
            var session = await _chatSessionRepository.GetById(sessionId);
            if (session == null)
                return ResponseGeneric<ChatSessionDocument>.Error("Sohbet bulunamadı");

            // 2) Doküman var mı ve hazır mı?
            var document = await _documentRepository.GetById(documentId);
            if (document == null)
                return ResponseGeneric<ChatSessionDocument>.Error("Doküman bulunamadı");

            if (document.Status != DocumentStatus.Ready)
                return ResponseGeneric<ChatSessionDocument>.Error("Doküman henüz işlenmedi");

            // 3) Zaten ekli mi?
            var exists = await _chatSessionDocumentRepository.GetAll()
                .AnyAsync(x => x.ChatSessionId == sessionId && x.DocumentId == documentId);
            if (exists)
                return ResponseGeneric<ChatSessionDocument>.Error("Doküman zaten bu sohbette");

            // 4) Ekle ve kaydet
            var link = new ChatSessionDocument
            {
                ChatSessionId = sessionId,
                DocumentId = documentId
            };
            _chatSessionDocumentRepository.Create(link);
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<ChatSessionDocument>.Success(link, "Doküman sohbete eklendi");
        }

        // Sohbetten dokümanı çıkarır
        public async Task<IResponse<ChatSessionDocument>> RemoveDocumentFromSession(Guid sessionId, Guid documentId)
        {
            var link = await _chatSessionDocumentRepository.GetAll()
                .FirstOrDefaultAsync(x => x.ChatSessionId == sessionId && x.DocumentId == documentId);
            if (link == null)
                return ResponseGeneric<ChatSessionDocument>.Error("Doküman bu sohbette değil");

            _chatSessionDocumentRepository.Delete(link);
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<ChatSessionDocument>.Success(link, "Doküman sohbetten çıkarıldı");
        }
    }
}