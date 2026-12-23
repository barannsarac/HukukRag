using HukukRag.Core.DTOs;
using HukukRag.Core.Entities;
using HukukRag.Core.Enums;
using HukukRag.DataAccess.Repositories;
using HukukRag.DataAccess.UnitOfWorks;
using HukukRag.Service.Interfaces;
using HukukRag.Service.Mappings;
using HukukRag.Service.Responses;
using Microsoft.EntityFrameworkCore;

namespace HukukRag.Service.Services
{
    public class FeedbackService : IFeedbackService
    {
        private readonly IGenericRepository<Feedback> _feedbackRepository;
        private readonly IGenericRepository<Message> _messageRepository;
        private readonly IUnitOfWork _unitOfWork;

        public FeedbackService(
            IGenericRepository<Feedback> feedbackRepository,
            IGenericRepository<Message> messageRepository,
            IUnitOfWork unitOfWork)
        {
            _feedbackRepository = feedbackRepository;
            _messageRepository = messageRepository;
            _unitOfWork = unitOfWork;
        }

        public async Task<IResponse<FeedbackDto>> Save(Guid messageId, Guid userId, SaveFeedbackRequest request)
        {
            // Yalnızca kendi sohbetindeki asistan cevabına geri bildirim verilebilir
            var canRate = await _messageRepository.GetAll()
                .AnyAsync(x => x.Id == messageId
                    && x.Role == MessageRole.Assistant
                    && x.ChatSession.UserId == userId);
            if (!canRate)
                return ResponseGeneric<FeedbackDto>.Error("Cevap bulunamadı");

            var comment = string.IsNullOrWhiteSpace(request.Comment) ? null : request.Comment.Trim();

            var feedback = await _feedbackRepository.GetAll()
                .FirstOrDefaultAsync(x => x.MessageId == messageId);
            if (feedback == null)
            {
                feedback = new Feedback { MessageId = messageId, IsHelpful = request.IsHelpful, Comment = comment };
                _feedbackRepository.Create(feedback);
            }
            else
            {
                feedback.IsHelpful = request.IsHelpful;
                feedback.Comment = comment;
                _feedbackRepository.Update(feedback);
            }
            await _unitOfWork.CommitAsync();

            return ResponseGeneric<FeedbackDto>.Success(feedback.ToDto(), "Geri bildirim kaydedildi");
        }
    }
}
