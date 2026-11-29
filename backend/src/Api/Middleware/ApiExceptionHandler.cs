using Application.Common;
using Application.Rag;
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Mvc;

namespace Api.Middleware;

/// <summary>Maps application exceptions to RFC 7807 ProblemDetails. Request bodies are never logged.</summary>
public class ApiExceptionHandler(IProblemDetailsService problemDetails, ILogger<ApiExceptionHandler> logger)
    : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext context, Exception exception, CancellationToken ct)
    {
        ProblemDetails problem;
        switch (exception)
        {
            case ValidationFailedException v:
                problem = new ValidationProblemDetails(v.Errors)
                {
                    Status = StatusCodes.Status400BadRequest,
                    Title = "Validation failed",
                };
                if (v.Code is not null) problem.Extensions["code"] = v.Code;
                break;
            case BadRequestException br:
                problem = new ProblemDetails { Status = StatusCodes.Status400BadRequest, Title = "Bad request", Detail = br.Message };
                problem.Extensions["code"] = br.Code;
                break;
            case NotFoundException n:
                problem = new ProblemDetails { Status = StatusCodes.Status404NotFound, Title = "Not found", Detail = n.Message };
                break;
            case ConflictException c:
                problem = new ProblemDetails { Status = StatusCodes.Status409Conflict, Title = "Conflict", Detail = c.Message };
                if (c.Code is not null) problem.Extensions["code"] = c.Code;
                break;
            case InvalidRangeException r:
                problem = new ProblemDetails
                {
                    Status = StatusCodes.Status400BadRequest,
                    Title = "Khoảng dòng không hợp lệ",
                    Detail = r.Message,
                };
                problem.Extensions["code"] = RagErrorCodes.InvalidRange;
                break;
            case UnauthorizedException u:
                problem = new ProblemDetails { Status = StatusCodes.Status401Unauthorized, Title = "Unauthorized", Detail = u.Message };
                break;
            case BadHttpRequestException b:
                // Kestrel (or RequestSizeLimitMiddleware) refusing the request itself; keep its status, never a 500.
                problem = new ProblemDetails
                {
                    Status = b.StatusCode,
                    Title = b.StatusCode == StatusCodes.Status413PayloadTooLarge ? "Request body too large" : "Bad request",
                };
                if (b.StatusCode == StatusCodes.Status413PayloadTooLarge) problem.Extensions["code"] = "REQUEST_TOO_LARGE";
                break;
            case RagException r:
                problem = RagProblemMapper.ToProblem(r);
                logger.LogWarning("RAG call failed: {Kind} {Code} (upstream {Status})", r.Kind, r.Code, r.UpstreamStatus);
                break;
            default:
                // Log the exception type/stack only; exception messages here never carry credentials.
                logger.LogError(exception, "Unhandled exception");
                problem = new ProblemDetails
                {
                    Status = StatusCodes.Status500InternalServerError,
                    Title = "Internal server error",
                };
                break;
        }

        context.Response.StatusCode = problem.Status!.Value;
        return await problemDetails.TryWriteAsync(new ProblemDetailsContext
        {
            HttpContext = context,
            ProblemDetails = problem,
            Exception = exception,
        });
    }
}
