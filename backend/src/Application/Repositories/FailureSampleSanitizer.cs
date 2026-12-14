using System.Globalization;
using System.Text;
using Application.Rag;

namespace Application.Repositories;

/// <summary>One file left out of the index, safe to store and show: <c>Path</c> is relative to the repository root.</summary>
public record FailureSampleDto(string Path, string? Language, string? Code);

/// <summary>
/// Cleans RAG's <c>failure_samples</c>, which the contract declares untrusted display data. A sample whose path is absolute
/// or can leave the repository is dropped, not repaired. Language and code are RAG vocabulary and are kept as sent, so a
/// value added later is passed through; only control characters go (PostgreSQL's jsonb cannot store U+0000).
/// </summary>
public static class FailureSampleSanitizer
{
    public const int MaxSamples = 20;
    public const int MaxPathLength = 300;

    public static IReadOnlyList<FailureSampleDto> Sanitize(IEnumerable<RagIndexFileFailure> samples)
    {
        var result = new List<FailureSampleDto>();
        foreach (var sample in samples)
        {
            if (result.Count == MaxSamples) break;
            if (SanitizePath(sample.Path) is { } path)
                result.Add(new FailureSampleDto(path, Clean(sample.Language), Clean(sample.Code)));
        }
        return result;
    }

    /// <returns>The relative path with <c>/</c> separators, or null when it must not be shown.</returns>
    public static string? SanitizePath(string? path)
    {
        if (path is null) return null;

        // Invisible characters go first: removed afterwards they could turn ".\0." into "..".
        var normalized = Clean(path)!.Replace('\\', '/');
        // An absolute path describes the server's disk: without its "/" it would still be shown, so it is dropped.
        if (normalized.StartsWith('/') || !IsRelative(normalized)) return null;
        if (normalized.Length <= MaxPathLength) return normalized;

        var length = char.IsHighSurrogate(normalized[MaxPathLength - 1]) ? MaxPathLength - 1 : MaxPathLength;
        var cut = normalized[..length];
        return IsRelative(cut) ? cut : null; // the cut can leave ".." at the end of "..name"
    }

    private static bool IsRelative(string path)
    {
        // "." and empty segments are skipped so "./~/x" is judged like "~/x".
        var segments = path.Split('/').Where(s => s is not ("" or ".")).ToList();
        return segments.Count > 0
               && !segments[0].StartsWith('~')
               && segments.All(s => s != ".." && !(s.Length >= 2 && char.IsAsciiLetter(s[0]) && s[1] == ':'));
    }

    /// <summary>Drops control characters, line separators and format characters such as the bidi overrides.</summary>
    internal static string? Clean(string? value)
    {
        if (value is null) return null;
        var clean = new StringBuilder(value.Length);
        foreach (var c in value)
        {
            if (char.GetUnicodeCategory(c) is UnicodeCategory.Control or UnicodeCategory.Format
                or UnicodeCategory.LineSeparator or UnicodeCategory.ParagraphSeparator) continue;
            clean.Append(c);
        }
        return clean.ToString();
    }
}
