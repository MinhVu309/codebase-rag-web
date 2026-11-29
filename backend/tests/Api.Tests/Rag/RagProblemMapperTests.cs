using Api.Middleware;
using Application.Rag;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Logging.Abstractions;

namespace Api.Tests.Rag;

public class RagProblemMapperTests
{
    [Theory]
    [InlineData(RagFailureKind.NotReady, "INDEX_NOT_READY", 409, "INDEX_NOT_READY")]
    [InlineData(RagFailureKind.NotFound, "FILE_NOT_FOUND", 404, "FILE_NOT_FOUND")]
    [InlineData(RagFailureKind.NotFound, "INDEX_NOT_FOUND", 404, "INDEX_NOT_FOUND")]
    [InlineData(RagFailureKind.Invalid, "INVALID_RANGE", 400, "INVALID_RANGE")]
    [InlineData(RagFailureKind.Invalid, "INVALID_REPO", 422, "INVALID_REPO")]
    [InlineData(RagFailureKind.Invalid, "REPO_TOO_LARGE", 422, "REPO_TOO_LARGE")]
    [InlineData(RagFailureKind.LlmError, "LLM_ERROR", 502, "LLM_ERROR")]
    [InlineData(RagFailureKind.Timeout, "TIMEOUT", 504, "TIMEOUT")]
    [InlineData(RagFailureKind.Unavailable, "RAG_UNAVAILABLE", 502, "RAG_UNAVAILABLE")]
    [InlineData(RagFailureKind.Internal, "INTERNAL_ERROR", 502, "RAG_UNAVAILABLE")]
    [InlineData(RagFailureKind.InvalidResponse, "RAG_INVALID_RESPONSE", 502, "RAG_UNAVAILABLE")]
    // A rejected API key is our deployment problem: shown to users as a generic outage, not as "unauthorized".
    [InlineData(RagFailureKind.Unauthorized, "UNAUTHORIZED", 502, "RAG_UNAVAILABLE")]
    public void Maps_Status_And_Stable_Code(RagFailureKind kind, string ragCode, int status, string code)
    {
        var problem = RagProblemMapper.ToProblem(new RagException(kind, ragCode, upstreamMessage: "internal detail"));

        Assert.Equal(status, problem.Status);
        Assert.Equal(code, problem.Extensions["code"]);
        Assert.False(string.IsNullOrWhiteSpace(problem.Detail));
        Assert.DoesNotContain("internal detail", problem.Detail);
    }

    [Fact]
    public void All_Indexes_Unavailable_Becomes_503_All_Sources_Unavailable_Without_Any_Source_Detail()
    {
        var outcomes = new[]
        {
            new RagRepositoryOutcome("11111111-1111-1111-1111-111111111111", "idx_SECRET_a", "abc", "unavailable", "index_not_ready", 0, 3),
            new RagRepositoryOutcome("22222222-2222-2222-2222-222222222222", "idx_SECRET_b", null, "unavailable", "index_not_found", 0, null),
        };

        var problem = RagProblemMapper.ToProblem(new RagAllIndexesUnavailableException(outcomes, 503, "upstream detail"));

        Assert.Equal(503, problem.Status);
        Assert.Equal("ALL_SOURCES_UNAVAILABLE", problem.Extensions["code"]);
        Assert.False(string.IsNullOrWhiteSpace(problem.Detail));
        var text = System.Text.Json.JsonSerializer.Serialize(problem, problem.GetType());
        foreach (var leak in new[] { "idx_SECRET", "index_not_ready", "index_not_found", "11111111", "ALL_INDEXES_UNAVAILABLE", "upstream detail", "repository_outcomes" })
            Assert.DoesNotContain(leak, text);
    }

    [Fact]
    public async Task ExceptionHandler_Writes_The_Mapped_Status_On_The_Response()
    {
        var writer = new RecordingProblemDetailsService();
        var handler = new ApiExceptionHandler(writer, NullLogger<ApiExceptionHandler>.Instance);
        var context = new DefaultHttpContext();

        var handled = await handler.TryHandleAsync(context,
            new RagException(RagFailureKind.NotReady, RagErrorCodes.IndexNotReady, 409), CancellationToken.None);

        Assert.True(handled);
        Assert.Equal(409, context.Response.StatusCode);
        Assert.Equal(409, writer.Last!.ProblemDetails.Status);
    }

    [Fact]
    public async Task ExceptionHandler_Adds_A_Code_To_A_Bad_Request_And_To_Rules_That_Ask_For_One()
    {
        var writer = new RecordingProblemDetailsService();
        var handler = new ApiExceptionHandler(writer, NullLogger<ApiExceptionHandler>.Instance);

        var context = new DefaultHttpContext();
        await handler.TryHandleAsync(context, new Application.Common.BadRequestException("nope", "FOCUS_NOT_IN_SCOPE"), CancellationToken.None);
        Assert.Equal(400, context.Response.StatusCode);
        Assert.Equal("FOCUS_NOT_IN_SCOPE", writer.Last!.ProblemDetails.Extensions["code"]);

        var errors = new Dictionary<string, string[]> { ["FocusRepositoryIds"] = ["dup"] };
        await handler.TryHandleAsync(new DefaultHttpContext(), new Application.Common.ValidationFailedException(errors, "INVALID_REQUEST"), CancellationToken.None);
        Assert.Equal("INVALID_REQUEST", writer.Last!.ProblemDetails.Extensions["code"]);

        // A validation failure without a code stays exactly as before: no code extension.
        await handler.TryHandleAsync(new DefaultHttpContext(), new Application.Common.ValidationFailedException(errors), CancellationToken.None);
        Assert.False(writer.Last!.ProblemDetails.Extensions.ContainsKey("code"));
    }

    private sealed class RecordingProblemDetailsService : IProblemDetailsService
    {
        public ProblemDetailsContext? Last { get; private set; }

        public ValueTask WriteAsync(ProblemDetailsContext context)
        {
            Last = context;
            return ValueTask.CompletedTask;
        }

        public ValueTask<bool> TryWriteAsync(ProblemDetailsContext context)
        {
            Last = context;
            return ValueTask.FromResult(true);
        }
    }
}
