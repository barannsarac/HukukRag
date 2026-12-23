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
    public class DocumentService : IDocumentService
    {
        private readonly IGenericRepository<Document> _documentRepository;
        private readonly IDocumentFileStore _fileStore;
        private readonly IUnitOfWork _unitOfWork;

        public DocumentService(
            IGenericRepository<Document> documentRepository,
            IDocumentFileStore fileStore,
            IUnitOfWork unitOfWork)
        {
            _documentRepository = documentRepository;
            _fileStore = fileStore;
            _unitOfWork = unitOfWork;
        }

        public async Task<IResponse<IEnumerable<DocumentDto>>> ListAll()
        {
            var documents = await _documentRepository.GetAll()
                .AsNoTracking()
                .Where(x => x.IsActive)
                .OrderByDescending(x => x.CreatedAt)
                .ToListAsync();

            return ResponseGeneric<IEnumerable<DocumentDto>>.Success(documents.Select(x => x.ToDto()).ToList());
        }

        public async Task<IResponse<DocumentDto>> GetById(Guid id)
        {
            var document = await _documentRepository.GetById(id);
            if (document == null || !document.IsActive)
                return ResponseGeneric<DocumentDto>.Error("Doküman bulunamadı");

            return ResponseGeneric<DocumentDto>.Success(document.ToDto());
        }

        public async Task<IResponse<DocumentDto>> Upload(Guid uploadedById, UploadDocumentRequest request, string fileName, Stream content)
        {
            // Tarayıcı tam yol gönderebilir; yalnızca dosya adını al
            fileName = Path.GetFileName(fileName);

            if (!string.Equals(Path.GetExtension(fileName), ".pdf", StringComparison.OrdinalIgnoreCase))
                return ResponseGeneric<DocumentDto>.Error("Yalnızca PDF dosyası yüklenebilir");

            // Uzantı yanıltıcı olabilir: gerçek PDF'ler "%PDF-" ile başlar
            using var buffer = new MemoryStream();
            await content.CopyToAsync(buffer);
            if (!buffer.GetBuffer().AsSpan(0, (int)buffer.Length).StartsWith("%PDF-"u8))
                return ResponseGeneric<DocumentDto>.Error("Dosya geçerli bir PDF değil");
            buffer.Position = 0;

            var document = new Document
            {
                Title = string.IsNullOrWhiteSpace(request.Title)
                    ? Path.GetFileNameWithoutExtension(fileName)
                    : request.Title.Trim(),
                FileName = fileName,
                DocumentType = request.DocumentType,
                Status = DocumentStatus.Processing,
                UploadedById = uploadedById
            };

            try
            {
                await _fileStore.Save(document.Id, buffer);
                _documentRepository.Create(document);
                await _unitOfWork.CommitAsync();
            }
            catch
            {
                // Kayıt tamamlanamadıysa diskte sahipsiz dosya bırakma
                _fileStore.Delete(document.Id);
                throw;
            }

            return ResponseGeneric<DocumentDto>.Success(document.ToDto(), "Doküman yüklendi, işleniyor");
        }

        // Pasife alır: eski cevapların kaynakları bu kayda bağlı olduğu için satır silinmez
        public async Task<IResponse<bool>> Delete(Guid id)
        {
            var document = await _documentRepository.GetById(id);
            if (document == null || !document.IsActive)
                return ResponseGeneric<bool>.Error("Doküman bulunamadı");

            document.IsActive = false;
            _documentRepository.Update(document);
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<bool>.Success(true, "Doküman silindi");
        }
    }
}
