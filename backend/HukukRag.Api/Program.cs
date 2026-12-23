using HukukRag.DataAccess;
using Scalar.AspNetCore;
using HukukRag.DataAccess.Repositories;
using HukukRag.DataAccess.UnitOfWorks;
using HukukRag.Service.Interfaces;
using HukukRag.Service.Services;



var builder = WebApplication.CreateBuilder(args);

builder.Services.AddScoped<IChatSessionDocumentService, ChatSessionDocumentService>();

// Add services to the container.

builder.Services.AddControllers();
// Learn more about configuring OpenAPI at https://aka.ms/aspnet/openapi
builder.Services.AddOpenApi();
// Veritabanı
builder.Services.AddDbContext<DatabaseConnection>();

// Repository ve UnitOfWork
builder.Services.AddScoped(typeof(IGenericRepository<>), typeof(Repository<>));
builder.Services.AddScoped<IUnitOfWork, UnitOfWork>();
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
