using Microsoft.AspNetCore.Authorization;
using Microsoft.OpenApi;

namespace HukukRag.Api.Extensions
{
    public static class OpenApiExtensions
    {
        // Scalar'da token girilebilmesi için API'nin Bearer (JWT) kullandığını belgeye ekler
        public static IServiceCollection AddOpenApiWithJwt(this IServiceCollection services)
        {
            return services.AddOpenApi(options =>
            {
                options.AddDocumentTransformer((document, context, cancellationToken) =>
                {
                    document.Components ??= new OpenApiComponents();
                    document.Components.SecuritySchemes ??= new Dictionary<string, IOpenApiSecurityScheme>();
                    document.Components.SecuritySchemes["Bearer"] = new OpenApiSecurityScheme
                    {
                        Type = SecuritySchemeType.Http,
                        Scheme = "bearer",
                        BearerFormat = "JWT"
                    };
                    return Task.CompletedTask;
                });

                // Yalnızca [Authorize] olan uç noktaları "token gerekir" diye işaretle
                options.AddOperationTransformer((operation, context, cancellationToken) =>
                {
                    if (context.Description.ActionDescriptor.EndpointMetadata.OfType<IAuthorizeData>().Any())
                    {
                        operation.Security ??= new List<OpenApiSecurityRequirement>();
                        operation.Security.Add(new OpenApiSecurityRequirement
                        {
                            [new OpenApiSecuritySchemeReference("Bearer", context.Document)] = new List<string>()
                        });
                    }
                    return Task.CompletedTask;
                });
            });
        }
    }
}
