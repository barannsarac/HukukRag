using HukukRag.Core.DTOs;
using HukukRag.Core.Enums;
using HukukRag.Service.Interfaces;

namespace HukukRag.Service.Rag
{
    // GEÇİCİ: Python servisi hazır olana kadar sabit bir cevap döndürür.
    // Gerçek RagClient yazılınca Program.cs'teki kayıt değiştirilip bu sınıf silinecek.
    public class FakeRagClient : IRagClient
    {
        public Task<RagAskResponse> Ask(RagAskRequest request, CancellationToken cancellationToken = default)
        {
            var documentId = request.DocumentIds[0];

            var response = new RagAskResponse(
                Answer: $"[SAHTE CEVAP] \"{request.Question}\" sorusu için örnek cevap. [Madde 1] [Geçici Madde 1]",
                ModelName: "fake",
                Sources: new List<RagSource>
                {
                    new(Guid.NewGuid(), documentId, ChunkType.Madde, 1, "Örnek madde", 1, "Örnek madde metni.", 0.9),
                    new(Guid.NewGuid(), documentId, ChunkType.GeciciMadde, 1, "Örnek geçici madde", 42, "Örnek geçici madde metni.", 0.8)
                });

            return Task.FromResult(response);
        }
    }
}
