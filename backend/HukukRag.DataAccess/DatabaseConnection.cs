using HukukRag.Core.Entities;
using Microsoft.EntityFrameworkCore;

namespace HukukRag.DataAccess
{
    public class DatabaseConnection : DbContext
    {
        #region Tablolar
        public DbSet<User> Users { get; set; }
        public DbSet<Document> Documents { get; set; }
        public DbSet<ChatSession> ChatSessions { get; set; }
        public DbSet<ChatSessionDocument> ChatSessionDocuments { get; set; }
        public DbSet<Message> Messages { get; set; }
        public DbSet<MessageSource> MessageSources { get; set; }
        public DbSet<Feedback> Feedbacks { get; set; }
        #endregion

        protected override void OnConfiguring(DbContextOptionsBuilder optionsBuilder)
        {
            // .\SQLEXPRESS: bilgisayarda kurulu SQL Server Express
            // TrustServerCertificate: yerel sunucuda sertifika hatasını önler
            optionsBuilder.UseSqlServer(
                "Server=.\\SQLEXPRESS;Database=HukukRagDb;Trusted_Connection=True;TrustServerCertificate=True;");
        }
    }
}
