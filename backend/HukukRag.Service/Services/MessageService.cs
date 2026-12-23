using System.Diagnostics;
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
    public class MessageService : IMessageService
    {
        private const int MaxQuestionLength = 2000;
        private const int HistoryMessageCount = 6; // Modele gönderilen son mesaj sayısı (3 soru-cevap)

        private readonly IGenericRepository<Message> _messageRepository;
        private readonly IGenericRepository<ChatSession> _chatSessionRepository;
        private readonly IGenericRepository<ChatSessionDocument> _chatSessionDocumentRepository;
        private readonly IRagClient _ragClient;
        private readonly IUnitOfWork _unitOfWork;

        public MessageService(
            IGenericRepository<Message> messageRepository,
            IGenericRepository<ChatSession> chatSessionRepository,
            IGenericRepository<ChatSessionDocument> chatSessionDocumentRepository,
            IRagClient ragClient,
            IUnitOfWork unitOfWork)
        {
            _messageRepository = messageRepository;
            _chatSessionRepository = chatSessionRepository;
            _chatSessionDocumentRepository = chatSessionDocumentRepository;
            _ragClient = ragClient;
            _unitOfWork = unitOfWork;
        }

        public async Task<IResponse<IEnumerable<MessageDto>>> ListBySession(Guid sessionId, Guid userId)
        {
            var owned = await _chatSessionRepository.GetAll()
                .AnyAsync(x => x.Id == sessionId && x.UserId == userId);
            if (!owned)
                return ResponseGeneric<IEnumerable<MessageDto>>.Error("Sohbet bulunamadı");

            var messages = await _messageRepository.GetAll()
                .AsNoTracking()
                .Include(x => x.Sources).ThenInclude(x => x.Document)
                .Include(x => x.Feedback)
                .Where(x => x.ChatSessionId == sessionId)
                .OrderBy(x => x.CreatedAt)
                .ToListAsync();

            return ResponseGeneric<IEnumerable<MessageDto>>.Success(messages.Select(x => x.ToDto()).ToList());
        }

        public async Task<IResponse<MessageDto>> Ask(Guid sessionId, Guid userId, AskQuestionRequest request, CancellationToken cancellationToken = default)
        {
            // 1) Soru geçerli mi?
            if (string.IsNullOrWhiteSpace(request.Question))
                return ResponseGeneric<MessageDto>.Error("Soru boş olamaz");

            var question = request.Question.Trim();
            if (question.Length > MaxQuestionLength)
                return ResponseGeneric<MessageDto>.Error($"Soru en fazla {MaxQuestionLength} karakter olabilir");

            // 2) Sohbet bu kullanıcının mı?
            var session = await _chatSessionRepository.GetAll()
                .FirstOrDefaultAsync(x => x.Id == sessionId && x.UserId == userId, cancellationToken);
            if (session == null)
                return ResponseGeneric<MessageDto>.Error("Sohbet bulunamadı");

            // 3) Hangi belgelerde aranacak?
            var documents = await _chatSessionDocumentRepository.GetAll()
                .Where(x => x.ChatSessionId == sessionId
                    && x.Document.IsActive
                    && x.Document.Status == DocumentStatus.Ready)
                .Select(x => x.Document)
                .ToDictionaryAsync(x => x.Id, cancellationToken);
            if (documents.Count == 0)
                return ResponseGeneric<MessageDto>.Error("Önce sohbete en az bir doküman ekleyin");

            // 4) Son mesajlar (eskiden yeniye)
            var history = await _messageRepository.GetAll()
                .Where(x => x.ChatSessionId == sessionId)
                .OrderByDescending(x => x.CreatedAt)
                .Take(HistoryMessageCount)
                .Select(x => new RagHistoryItem(x.Role, x.Content))
                .ToListAsync(cancellationToken);
            history.Reverse();

            // 5) RAG servisine sor
            var userMessage = new Message
            {
                ChatSessionId = sessionId,
                Role = MessageRole.User,
                Content = question
            };

            var stopwatch = Stopwatch.StartNew();
            RagAskResponse answer;
            try
            {
                answer = await _ragClient.Ask(
                    new RagAskRequest(question, documents.Keys.ToList(), history), cancellationToken);
            }
            catch (HttpRequestException)
            {
                return ResponseGeneric<MessageDto>.Error("Cevap servisine ulaşılamadı, lütfen tekrar deneyin");
            }
            stopwatch.Stop();

            // 6) Soru ve cevabı birlikte kaydet: cevapsız soru geçmişte kalmaz
            var assistantMessage = new Message
            {
                ChatSessionId = sessionId,
                Role = MessageRole.Assistant,
                Content = answer.Answer,
                ModelName = answer.ModelName,
                LatencyMs = (int)stopwatch.ElapsedMilliseconds,
                Sources = answer.Sources
                    .Where(x => documents.ContainsKey(x.DocumentId)) // Yalnızca bu sohbetin belgeleri
                    .Select(x => new MessageSource
                    {
                        DocumentId = x.DocumentId,
                        Document = documents[x.DocumentId],
                        ChunkId = x.ChunkId,
                        ChunkType = x.ChunkType,
                        MaddeNo = x.MaddeNo,
                        MaddeBaslik = x.MaddeBaslik,
                        Sayfa = x.Sayfa,
                        Excerpt = x.Excerpt,
                        Score = x.Score
                    })
                    .ToList()
            };

            _messageRepository.Create(userMessage);
            _messageRepository.Create(assistantMessage);
            session.UpdatedAt = DateTime.UtcNow; // Sohbet listesinde üste çıksın
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<MessageDto>.Success(assistantMessage.ToDto());
        }
    }
}
