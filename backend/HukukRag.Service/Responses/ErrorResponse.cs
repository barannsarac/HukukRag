namespace HukukRag.Service.Responses
{
    public class ErrorResponse<T> : ResponseGeneric<T>
    {
        public ErrorResponse(string message) : base(default, false, message) { }
    }
}