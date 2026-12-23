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

        protected override void OnModelCreating(ModelBuilder modelBuilder)
        {
            base.OnModelCreating(modelBuilder);

            // Aynı e-posta ile iki hesap açılamaz.
            // Uzunluk sınırı şart: SQL Server nvarchar(max) sütuna indeks koyamaz.
            modelBuilder.Entity<User>(b =>
            {
                b.Property(x => x.Email).HasMaxLength(256);
                b.HasIndex(x => x.Email).IsUnique();
            });

            // Aynı belge bir sohbete iki kez eklenemez
            modelBuilder.Entity<ChatSessionDocument>()
                .HasIndex(x => new { x.ChatSessionId, x.DocumentId })
                .IsUnique();

            // Kaynak olarak kullanılmış belge veritabanından silinemez (bunun yerine IsActive = false)
            modelBuilder.Entity<MessageSource>()
                .HasOne(x => x.Document)
                .WithMany(x => x.MessageSources)
                .HasForeignKey(x => x.DocumentId)
                .OnDelete(DeleteBehavior.Restrict);
        }
    }
}
