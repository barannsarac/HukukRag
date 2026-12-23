using HukukRag.Core.DTOs;

namespace HukukRag.Service.Interfaces
{
    // Belgeler tüm kullanıcılara ortaktır. Yükleme ve silme yetkisi (Admin) controller'da kontrol edilecek.
    public interface IDocumentService
    {
        Task<IResponse<IEnumerable<DocumentDto>>> ListAll();
        Task<IResponse<DocumentDto>> GetById(Guid id);

        // PDF'i diske, bilgisini veritabanına kaydeder. Belge Processing durumunda başlar.
        Task<IResponse<DocumentDto>> Upload(Guid uploadedById, UploadDocumentRequest request, string fileName, Stream content);

        // Kaydı silmez, pasife alır
        Task<IResponse<bool>> Delete(Guid id);
    }
}
