using HukukRag.Core.DTOs;

namespace HukukRag.Service.Interfaces
{
    public interface IMessageService
    {
        // Sohbet geçmişi (kaynaklar ve geri bildirimle birlikte, eskiden yeniye)
        Task<IResponse<IEnumerable<MessageDto>>> ListBySession(Guid sessionId, Guid userId);

        // Soruyu RAG servisine sorar, soruyu ve cevabı kaydeder, cevabı döndürür
        Task<IResponse<MessageDto>> Ask(Guid sessionId, Guid userId, AskQuestionRequest request, CancellationToken cancellationToken = default);
    }
}
