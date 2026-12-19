namespace HukukRag.DataAccess.UnitOfWorks
{
    // Repository'lerin biriktirdiği değişiklikleri (ekle/güncelle/sil) tek seferde veritabanına yazar.
    // Ya hepsi kaydedilir ya hiçbiri (tek SaveChanges = tek transaction).
    public interface IUnitOfWork
    {
        Task CommitAsync();
        void Commit();
    }
}
