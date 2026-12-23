using HukukRag.Service.Interfaces;

namespace HukukRag.Service.Storage
{
    // PDF'leri yerel diskte saklar
    public class LocalDocumentFileStore : IDocumentFileStore
    {
        private readonly string _rootPath;

        public LocalDocumentFileStore(string rootPath)
        {
            _rootPath = rootPath;
        }

        public async Task Save(Guid documentId, Stream content)
        {
            Directory.CreateDirectory(_rootPath);
            await using var file = File.Create(GetPath(documentId));
            await content.CopyToAsync(file);
        }

        public void Delete(Guid documentId)
        {
            var path = GetPath(documentId);
            if (File.Exists(path))
                File.Delete(path);
        }

        // Kullanıcının verdiği ad yolda kullanılmaz; böylece "../" gibi adlar sorun çıkaramaz
        private string GetPath(Guid documentId) => Path.Combine(_rootPath, $"{documentId}.pdf");
    }
}
