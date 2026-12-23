namespace HukukRag.Service.Interfaces
{
    // Veri taşıyan cevapların interface'i (dosya adı kurstaki gibi IResponse1)
    public interface IResponse<T> : IResponse
    {
        T? Data { get; }
    }
}
