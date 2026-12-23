using HukukRag.Core.Entities;

namespace HukukRag.Service.Interfaces
{
    // Bağlantı tablosu: hangi sohbet hangi dokümanlar üzerinde yapılıyor
    public interface IChatSessionDocumentService
    {
        // Sohbetin dokümanlarını getirir (RAG aramasında filtre olarak kullanılacak)
        Task<IResponse<IEnumerable<Document>>> GetDocumentsBySession(Guid sessionId);

        // Sohbete doküman ekler
        Task<IResponse<ChatSessionDocument>> AddDocumentToSession(Guid sessionId, Guid documentId);

        // Sohbetten dokümanı çıkarır
        Task<IResponse<ChatSessionDocument>> RemoveDocumentFromSession(Guid sessionId, Guid documentId);
    }
}
