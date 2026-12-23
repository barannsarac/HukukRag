using HukukRag.Core.DTOs;
using HukukRag.Core.Entities;
using HukukRag.DataAccess.Repositories;
using HukukRag.Service.Interfaces;
using HukukRag.Service.Mappings;
using HukukRag.Service.Responses;
using Microsoft.EntityFrameworkCore;

namespace HukukRag.Service.Services
{
    public class UserService : IUserService
    {
        private readonly IGenericRepository<User> _userRepository;

        public UserService(IGenericRepository<User> userRepository)
        {
            _userRepository = userRepository;
        }

        public async Task<IResponse<IEnumerable<UserDto>>> ListAll()
        {
            var users = await _userRepository.GetAll()
                .AsNoTracking()
                .OrderBy(x => x.FullName)
                .ToListAsync();

            return ResponseGeneric<IEnumerable<UserDto>>.Success(users.Select(x => x.ToDto()).ToList());
        }

        public async Task<IResponse<UserDto>> GetById(Guid id)
        {
            var user = await _userRepository.GetById(id);
            if (user == null)
                return ResponseGeneric<UserDto>.Error("Kullanıcı bulunamadı");

            return ResponseGeneric<UserDto>.Success(user.ToDto());
        }
    }
}
