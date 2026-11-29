using FluentValidation;

namespace Application.Common;

/// <summary>Error codes a validation rule can attach with <c>WithErrorCode</c> to have them surface as the 400's <c>code</c>.</summary>
public static class ValidationCodes
{
    public const string InvalidRequest = "INVALID_REQUEST";
}

public static class ValidatorExtensions
{
    public static async Task EnsureValidAsync<T>(this IValidator<T> validator, T instance, CancellationToken ct)
    {
        var result = await validator.ValidateAsync(instance, ct);
        if (result.IsValid) return;

        var errors = result.Errors
            .GroupBy(e => e.PropertyName)
            .ToDictionary(g => g.Key, g => g.Select(e => e.ErrorMessage).ToArray());
        var code = result.Errors.Any(e => e.ErrorCode == ValidationCodes.InvalidRequest) ? ValidationCodes.InvalidRequest : null;
        throw new ValidationFailedException(errors, code);
    }
}
