namespace HukukRag.Service.Interfaces
{
    // PDF dosyalarının saklandığı yer. Dosya adı belgenin Id'sidir: {documentId}.pdf
    public interface IDocumentFileStore
    {
        Task Save(Guid documentId, Stream content);
        void Delete(Guid documentId);
    }
}
