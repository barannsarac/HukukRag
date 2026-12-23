using HukukRag.Core.DTOs;

namespace HukukRag.Service.Interfaces
{
    // Bağlantı tablosu: hangi sohbet hangi dokümanlar üzerinde yapılıyor
    public interface IChatSessionDocumentService
    {
        // Sohbetin dokümanlarını getirir
        Task<IResponse<IEnumerable<DocumentDto>>> GetDocumentsBySession(Guid sessionId, Guid userId);

        // Sohbete doküman ekler
        Task<IResponse<DocumentDto>> AddDocumentToSession(Guid sessionId, Guid userId, Guid documentId);

        // Sohbetten dokümanı çıkarır
        Task<IResponse<bool>> RemoveDocumentFromSession(Guid sessionId, Guid userId, Guid documentId);
    }
}
