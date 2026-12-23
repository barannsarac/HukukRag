namespace HukukRag.Service.Interfaces
{
    public interface IResponse
    {
        bool IsSuccess { get; }
        string? Message { get; }
    }
}
