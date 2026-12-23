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

builder.Services.AddControllers();
// Learn more about configuring OpenAPI at https://aka.ms/aspnet/openapi
builder.Services.AddOpenApi();

// Veritabanı
builder.Services.AddDbContext<DatabaseConnection>();

// Repository ve UnitOfWork
builder.Services.AddScoped(typeof(IGenericRepository<>), typeof(Repository<>));
builder.Services.AddScoped<IUnitOfWork, UnitOfWork>();

// Servisler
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

app.UseAuthorization();

app.MapControllers();

app.Run();
