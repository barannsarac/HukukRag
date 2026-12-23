using HukukRag.Core.DTOs;

namespace HukukRag.Service.Interfaces
{
    // Python RAG servisiyle konuşan istemci. Servise ulaşılamazsa HttpRequestException fırlatır.
    public interface IRagClient
    {
        Task<RagAskResponse> Ask(RagAskRequest request, CancellationToken cancellationToken = default);
    }
}
