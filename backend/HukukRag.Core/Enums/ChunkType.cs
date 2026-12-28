namespace HukukRag.Core.Enums
{
    // Kaynak gösterilen parçanın türü. "Madde 1" ile "Geçici Madde 1" bununla ayrılır.
    public enum ChunkType
    {
        Madde = 0,
        GeciciMadde = 1,
        Tablo = 2,  // Örn. Ceza Cetveli
        Imza = 3,   // İmza bloğu
        Metin = 4,  // Maddelere ayrılmamış belgelerdeki bölüm veya paragraf
        EkMadde = 5 // Kanunlardaki "Ek Madde 1"
    }
}
