
using HukukRag.Core.Entities;
using HukukRag.Core.Enums;
using HukukRag.DataAccess.Repositories;
using HukukRag.DataAccess.UnitOfWorks;
using HukukRag.Service.Interfaces;
using HukukRag.Service.Responses;
using Microsoft.EntityFrameworkCore;
namespace HukukRag.Service.Services
{
    public class ChatSessionService : IChatSessionService

    {
        private readonly IGenericRepository<ChatSession> _chatSessionRepository;
        public ChatSessionService(IGenericRepository<ChatSession> chatSessionRepository)
        {
            _chatSessionRepository = chatSessionRepository;
        }

        public Task<IResponse<ChatSession>> Create(ChatSession chatSession)
        {
            throw new NotImplementedException();
        }

        public Task<IResponse<ChatSession>> Delete(Guid id)
        {
            throw new NotImplementedException();
        }

        public Task<IResponse<ChatSession>> GetById(Guid id)
        {
            throw new NotImplementedException();
        }

        public Task<IResponse<IEnumerable<ChatSession>>> ListAll()
        {
            throw new NotImplementedException();
        }

        public Task<IResponse<ChatSession>> Update(ChatSession chatSession)
        {
            throw new NotImplementedException();
        }
    }
}

