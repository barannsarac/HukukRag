namespace HukukRag.Core.Enums
{
    public enum DocumentStatus
    {
        Processing = 0, // Python servisi PDF'i bölüp Qdrant'a yüklüyor
        Ready = 1,      // Soru sormaya hazır
        Failed = 2      // İşlenemedi, sebebi Document.ErrorMessage'da
    }
}
