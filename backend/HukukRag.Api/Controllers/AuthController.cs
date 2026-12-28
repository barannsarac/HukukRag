using HukukRag.Api.Extensions;
using HukukRag.Core.DTOs;
using HukukRag.Service.Interfaces;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace HukukRag.Api.Controllers
{
    [ApiController]
    [Route("api/auth")]
    public class AuthController : ControllerBase
    {
        private readonly IAuthService _authService;
        private readonly IUserService _userService;

        public AuthController(IAuthService authService, IUserService userService)
        {
            _authService = authService;
            _userService = userService;
        }

        // POST /api/auth/register
        [HttpPost("register")]
        public async Task<IActionResult> Register(RegisterRequest request)
        {
            var response = await _authService.Register(request);
            return response.IsSuccess ? Ok(response) : BadRequest(response);
        }

        // POST /api/auth/login
        [HttpPost("login")]
        public async Task<IActionResult> Login(LoginRequest request)
        {
            var response = await _authService.Login(request);
            return response.IsSuccess ? Ok(response) : Unauthorized(response);
        }

        // GET /api/auth/me (token gerekir)
        [Authorize]
        [HttpGet("me")]
        public async Task<IActionResult> Me()
        {
            var response = await _userService.GetById(User.GetUserId());
            return response.IsSuccess ? Ok(response) : NotFound(response);
        }
    }
}
