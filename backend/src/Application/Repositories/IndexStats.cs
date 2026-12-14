using System.Text.Json;
using System.Text.Json.Serialization;
using Application.Rag;

namespace Application.Repositories;

/// <summary>Index counts for one language. A count RAG did not report for that language is 0.</summary>
public record LanguageStatsDto(string Language, int Files, int ChunkedFiles, int Chunks, int Failed);

/// <summary>
/// What is kept in <c>CodeRepository.Stats</c> (jsonb). Every member is optional so rows written before Contract v0.4,
/// which hold only <c>{files, chunks}</c>, keep reading. Failure samples are sanitized before they get here.
/// </summary>
internal record IndexStats(
    int? Files = null,
    int? Chunks = null,
    IReadOnlyList<LanguageStatsDto>? Languages = null,
    int? ParseFailures = null,
    IReadOnlyList<FailureSampleDto>? FailureSamples = null)
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web)
    {
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
    };

    /// <returns>The JSON to store, or null when RAG sent no stats (the index is not ready yet, or failed).</returns>
    public static string? ToJson(RagIndexStatus s) =>
        s.Files is null && s.Chunks is null
            ? null
            : JsonSerializer.Serialize(new IndexStats(
                s.Files,
                s.Chunks,
                MergeByLanguage(s),
                s.ParseFailures,
                s.FailureSamples is null ? null : FailureSampleSanitizer.Sanitize(s.FailureSamples)), Json);

    /// <summary>Stats is informational: a missing or malformed value reads as empty and never breaks an endpoint.</summary>
    public static IndexStats Parse(string? json)
    {
        if (json is null) return new IndexStats();
        try
        {
            return JsonSerializer.Deserialize<IndexStats>(json, Json) ?? new IndexStats();
        }
        catch (JsonException)
        {
            return new IndexStats();
        }
    }

    /// <summary>One row per language named by any of RAG's maps, most files first; null when RAG sent none of them.</summary>
    private static List<LanguageStatsDto>? MergeByLanguage(RagIndexStatus s)
    {
        IReadOnlyDictionary<string, int>?[] maps =
            [s.FilesByLanguage, s.ChunkedFilesByLanguage, s.ChunksByLanguage, s.FailedByLanguage];
        if (maps.All(m => m is null)) return null;

        return maps.SelectMany(m => m?.Keys ?? [])
            .Distinct(StringComparer.Ordinal)
            .Select(language => new LanguageStatsDto(
                FailureSampleSanitizer.Clean(language)!,
                s.FilesByLanguage?.GetValueOrDefault(language) ?? 0,
                s.ChunkedFilesByLanguage?.GetValueOrDefault(language) ?? 0,
                s.ChunksByLanguage?.GetValueOrDefault(language) ?? 0,
                s.FailedByLanguage?.GetValueOrDefault(language) ?? 0))
            .OrderByDescending(l => l.Files)
            .ThenBy(l => l.Language, StringComparer.Ordinal)
            .ToList();
    }
}
