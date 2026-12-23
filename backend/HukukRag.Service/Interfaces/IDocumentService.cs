using HukukRag.Core.Entities;

namespace HukukRag.Service.Interfaces
{
    public interface IDocumentService
    {
        Task<IResponse<IEnumerable<Document>>> ListAll();
        Task<IResponse<Document>> GetById(Guid id);
        Task<IResponse<Document>> Create(Document document);
        Task<IResponse<Document>> Update(Document document);
        Task<IResponse<Document>> Delete(Guid id);
    }
}
