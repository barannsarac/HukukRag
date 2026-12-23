using HukukRag.Service.Interfaces;

namespace HukukRag.Service.Responses
{
    public class ResponseGeneric<T> : Response, IResponse<T>
    {
        public T? Data { get; }

        public ResponseGeneric(T? data, bool isSuccess, string message = "") : base(isSuccess, message)
        {
            Data = data;
        }

        public static ResponseGeneric<T> Success(T? data, string message = "")
        {
            return new ResponseGeneric<T>(data, true, message);
        }

        // "new": Response.Error'ı bilerek gizliyoruz (aynı imza)
        public new static ResponseGeneric<T> Error(string message = "")
        {
            return new ResponseGeneric<T>(default, false, message);
        }
    }
}
