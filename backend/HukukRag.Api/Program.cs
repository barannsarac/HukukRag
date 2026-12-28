using System.Text.Json.Serialization;
using HukukRag.Api.Extensions;
using HukukRag.DataAccess;
using HukukRag.DataAccess.Repositories;
using HukukRag.DataAccess.UnitOfWorks;
using HukukRag.Service.Interfaces;
using HukukRag.Service.Rag;
using HukukRag.Service.Services;
using HukukRag.Service.Storage;
using Scalar.AspNetCore;

var builder = WebApplication.CreateBuilder(args);

// Add services to the container.

// Enum'lar JSON'da sayı yerine adıyla görünsün: "role": "User"
builder.Services.AddControllers()
    .AddJsonOptions(o => o.JsonSerializerOptions.Converters.Add(new JsonStringEnumConverter()));
builder.Services.ConfigureHttpJsonOptions(o => o.SerializerOptions.Converters.Add(new JsonStringEnumConverter())); // OpenAPI belgesi için
// Learn more about configuring OpenAPI at https://aka.ms/aspnet/openapi
builder.Services.AddOpenApiWithJwt();

// Kimlik doğrulama
builder.Services.AddJwtAuthentication(builder.Configuration);

// Veritabanı
builder.Services.AddDbContext<DatabaseConnection>();

// Repository ve UnitOfWork
builder.Services.AddScoped(typeof(IGenericRepository<>), typeof(Repository<>));
builder.Services.AddScoped<IUnitOfWork, UnitOfWork>();

// Servisler
builder.Services.AddScoped<IAuthService, AuthService>();
builder.Services.AddScoped<IUserService, UserService>();
builder.Services.AddScoped<IDocumentService, DocumentService>();
builder.Services.AddScoped<IChatSessionService, ChatSessionService>();
builder.Services.AddScoped<IChatSessionDocumentService, ChatSessionDocumentService>();
builder.Services.AddScoped<IMessageService, MessageService>();
builder.Services.AddScoped<IFeedbackService, FeedbackService>();

// GEÇİCİ: Python servisi hazır olunca gerçek RagClient ile değiştirilecek
builder.Services.AddScoped<IRagClient, FakeRagClient>();

// Yüklenen PDF'lerin klasörü (appsettings.json, Api projesinin klasörüne göre)
var documentsPath = builder.Configuration["DocumentStorage:RootPath"]
    ?? throw new InvalidOperationException("DocumentStorage:RootPath ayarı eksik");
builder.Services.AddSingleton<IDocumentFileStore>(
    new LocalDocumentFileStore(Path.GetFullPath(documentsPath, builder.Environment.ContentRootPath)));

var app = builder.Build();

// Configure the HTTP request pipeline.
if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();
    app.MapScalarApiReference(); // API test arayüzü: /scalar
}

app.UseHttpsRedirection();

app.UseAuthentication(); // Kimsin? (token'ı okur)
app.UseAuthorization();  // Yetkin var mı? ([Authorize])

app.MapControllers();

app.Run();
