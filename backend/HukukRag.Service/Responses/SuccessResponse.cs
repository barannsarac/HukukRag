namespace HukukRag.Service.Responses
{
    public class SuccessResponse<T> : ResponseGeneric<T>
    {
        public SuccessResponse(T data, string message = "") : base(data, true, message) { }
    }
}
