using Domain.Entities;
using Domain.Enums;

namespace Application.Repositories;

/// <summary>Omitting <c>Ref</c> makes RAG index the repository's default branch.</summary>
public record ImportRepositoryRequest(string? RepoUrl, string? Ref);

/// <summary>
/// What the frontend sees. The RAG <c>index_id</c> is intentionally absent: the frontend never talks to RAG (D10).
/// <c>Stale</c> is true when RAG could not be reached just now and this is the last known state.
/// <c>Languages</c>, <c>ParseFailures</c> and <c>FailureSamples</c> are null when RAG did not report them (no stats yet,
/// or indexed before Contract v0.4). <c>Partial</c>: ready, but some files could not be parsed and are not searchable.
/// </summary>
public record RepositoryDto(
    Guid Id,
    Guid ProjectId,
    string RepoUrl,
    string? Ref,
    string Status,
    string? Stage,
    int FilesDone,
    int TotalFiles,
    string? CommitSha,
    int? Files,
    int? Chunks,
    IReadOnlyList<LanguageStatsDto>? Languages,
    int? ParseFailures,
    IReadOnlyList<FailureSampleDto>? FailureSamples,
    bool Partial,
    string? ErrorCode,
    bool IsActive,
    bool Stale,
    DateTimeOffset CreatedAt,
    DateTimeOffset UpdatedAt)
{
    public static RepositoryDto From(CodeRepository r, string? activeIndexId, bool stale = false)
    {
        var stats = IndexStats.Parse(r.Stats);

        return new RepositoryDto(
            r.Id, r.ProjectId, r.RepoUrl, r.Ref,
            r.Status.ToString().ToLowerInvariant(), r.Stage, r.FilesDone, r.TotalFiles, r.CommitSha,
            stats.Files, stats.Chunks, stats.Languages, stats.ParseFailures, stats.FailureSamples,
            Partial: r.Status == IndexStatus.Ready && stats.ParseFailures > 0,
            r.ErrorCode,
            IsActive: r.IndexId is not null && r.IndexId == activeIndexId,
            stale, r.CreatedAt, r.UpdatedAt);
    }

    public static bool IsTerminal(IndexStatus status) => status is IndexStatus.Ready or IndexStatus.Failed;
}
