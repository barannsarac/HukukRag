using HukukRag.Core.Entities;

namespace HukukRag.Service.Interfaces
{
    public interface IFeedbackService
    {
        Task<IResponse<IEnumerable<Feedback>>> ListAll();
        Task<IResponse<Feedback>> GetById(Guid id);
        Task<IResponse<Feedback>> Create(Feedback feedback);
        Task<IResponse<Feedback>> Update(Feedback feedback);
        Task<IResponse<Feedback>> Delete(Guid id);
    }
}
