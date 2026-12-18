using HukukRag.Core.Enums;

namespace HukukRag.Core.Entities
{
    public class User : BaseEntity
    {
        public string Email { get; set; } = null!;         // Benzersiz olacak
        public string PasswordHash { get; set; } = null!;  // BCrypt ile hashlenmis olacak
        public string FullName { get; set; } = null!;
        public UserRole Role { get; set; } = UserRole.User;

        public ICollection<Document> Documents { get; set; } = new List<Document>();       // Yüklediği belgeler
        public ICollection<ChatSession> ChatSessions { get; set; } = new List<ChatSession>();
    }
}
