namespace Application.Common;

/// <summary>Base for errors the API maps to a ProblemDetails response.</summary>
public abstract class AppException(string message) : Exception(message);

/// <param name="errors">Messages per property.</param>
/// <param name="code">Optional stable machine-readable code (the <c>code</c> extension of the 400), set when a rule asks for one.</param>
public sealed class ValidationFailedException(IDictionary<string, string[]> errors, string? code = null)
    : AppException("One or more validation errors occurred.")
{
    public IDictionary<string, string[]> Errors { get; } = errors;
    public string? Code { get; } = code;
}

/// <summary>A well-formed request that is refused with 400 and a stable <c>code</c> (for example FOCUS_NOT_IN_SCOPE).</summary>
public sealed class BadRequestException(string message, string code) : AppException(message)
{
    public string Code { get; } = code;
}

/// <param name="code">Optional stable machine-readable code the frontend can branch on.</param>
public sealed class ConflictException(string message, string? code = null) : AppException(message)
{
    public string? Code { get; } = code;
}

/// <summary>The requested line range of a file is invalid (before any call to RAG). Mapped to 400 with code INVALID_RANGE.</summary>
public sealed class InvalidRangeException(string message) : AppException(message);

public sealed class UnauthorizedException(string message) : AppException(message);

/// <summary>
/// The resource does not exist OR belongs to someone else. The two cases are deliberately
/// indistinguishable so ids of other users' projects/repositories cannot be probed.
/// </summary>
public sealed class NotFoundException(string message) : AppException(message);
