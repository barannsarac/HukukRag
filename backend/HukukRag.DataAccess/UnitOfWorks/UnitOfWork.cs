namespace HukukRag.DataAccess.UnitOfWorks
{
    public class UnitOfWork : IUnitOfWork
    {
        // Repository'lerle AYNI DatabaseConnection nesnesi gelir (Program.cs'te Scoped kayıt sayesinde).
        // Böylece repository'lerin not ettiği tüm değişiklikler burada tek seferde kaydedilir.
        private readonly DatabaseConnection _dbContext;

        public UnitOfWork(DatabaseConnection dbContext)
        {
            _dbContext = dbContext;
        }

        public async Task CommitAsync()
        {
            await _dbContext.SaveChangesAsync();
        }

        public void Commit()
        {
            _dbContext.SaveChanges();
        }
    }
}
