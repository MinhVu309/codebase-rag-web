using System.Text.Json;
using Domain.Entities;
using Domain.Enums;

namespace Application.Chat;

/// <summary>
/// <c>InitialRepositoryId</c>: the repository (of this project, ready) the conversation starts with; it becomes the first
/// member of its Scope. Optional while RAG_QUERY_API=single (then the project's active repository is used if it is
/// ready, else the Scope starts empty); required while RAG_QUERY_API=multi.
/// </summary>
public record CreateConversationRequest(string? Title, Guid? InitialRepositoryId = null);

/// <summary>Rename. <c>Title</c> is required; it is trimmed, then must be 1-<see cref="ChatRules.MaxTitleLength"/> characters with no control characters.</summary>
public record UpdateConversationRequest(string? Title);

/// <summary>
/// A single-turn question (RAG keeps no history). <c>TopK</c> defaults to <see cref="ChatRules.DefaultTopK"/>.
/// <c>FocusRepositoryIds</c> (RAG_QUERY_API=multi only; ignored otherwise): repositories of the conversation's Scope to
/// look at first. Null or empty = the whole Scope; no duplicates; at most the Scope cap.
/// </summary>
public record AskRequest(string? Question, int? TopK, List<Guid>? FocusRepositoryIds = null);

public record ConversationDto(Guid Id, Guid ProjectId, string Title, DateTimeOffset CreatedAt);

public record ConversationSummaryDto(
    Guid Id,
    string Title,
    DateTimeOffset CreatedAt,
    DateTimeOffset LastActivityAt,
    int MessageCount);

/// <summary>
/// Citation snapshot (D14). Stored with the message at answer time so it stays readable after the repository or its
/// RAG index is gone: the frontend shows <c>Snippet</c> (labelled "phiên bản cũ") when the file can no longer be fetched.
/// <c>RepositoryId</c>/<c>CommitSha</c> say which version of which repository the citation came from.
/// <c>DisplayName</c> ("owner/repo") is set by multi-repository answers, null for older ones and for RAG_QUERY_API=single.
/// There is no index id here, ever.
/// </summary>
public record CitationDto(
    int RefId,
    string FilePath,
    string? Symbol,
    string? SymbolKind,
    int StartLine,
    int EndLine,
    string Snippet,
    double? Score,
    Guid RepositoryId,
    string? CommitSha,
    string? DisplayName = null);

/// <summary>A Scope member at the time a question was asked (<see cref="MessageDto.ScopeSnapshot"/>).</summary>
public record ScopeSnapshotDto(Guid RepositoryId, string DisplayName, string? CommitSha);

/// <summary>
/// One Scope member as the answer saw it (<see cref="MessageDto.Sources"/>), projected from the stored snapshot.
/// <c>Outcome</c>/<c>Reason</c> are RAG's (or the Web's own: <c>unavailable</c> + <c>repository_not_ready</c>/<c>repository_deleted</c>,
/// <c>unknown</c> + <c>request_failed</c> when the whole call failed). <c>Focused</c>: the user chose it as Focus.
/// <c>UsedAsFallback</c>: it was searched only because Focus did not suffice or was unavailable.
/// </summary>
public record SourceDto(
    Guid RepositoryId,
    string DisplayName,
    string? CommitSha,
    bool Focused,
    bool UsedAsFallback,
    string Outcome,
    string? Reason,
    int? EvidenceCount,
    int? LatencyMs);

/// <summary>
/// A message as the browser sees it. The D40 fields (everything after <c>CreatedAt</c>) are null for messages asked
/// before multi-repository mode and for every message while RAG_QUERY_API=single. A user message carries only
/// <c>FocusRepositoryIds</c> (the Focus as submitted, <c>[]</c> = whole Scope). An assistant message carries the rest,
/// projected from the stored snapshot; on a failed turn the status/fallback fields are null but <c>ScopeSnapshot</c> and
/// <c>Sources</c> still say what was in the Scope and what became of each repository.
/// </summary>
public record MessageDto(
    Guid Id,
    Guid ConversationId,
    string Role,
    string Content,
    IReadOnlyList<CitationDto> Citations,
    int? LatencyMs,
    string? ErrorCode,
    DateTimeOffset CreatedAt,
    string? ExecutionStatus = null,
    string? AnswerStatus = null,
    bool? FallbackTriggered = null,
    string? FallbackReason = null,
    IReadOnlyList<ScopeSnapshotDto>? ScopeSnapshot = null,
    IReadOnlyList<Guid>? FocusRepositoryIds = null,
    IReadOnlyList<SourceDto>? Sources = null)
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public static string SerializeCitations(IReadOnlyList<CitationDto> citations) =>
        JsonSerializer.Serialize(citations, Json);

    public static MessageDto From(Message m)
    {
        IReadOnlyList<CitationDto> citations = [];
        if (!string.IsNullOrEmpty(m.Citations))
        {
            try
            {
                citations = JsonSerializer.Deserialize<List<CitationDto>>(m.Citations, Json) ?? [];
            }
            catch (JsonException)
            {
                // A corrupt snapshot must not make the whole history unreadable.
            }
        }

        var dto = new MessageDto(m.Id, m.ConversationId, m.Role.ToString().ToLowerInvariant(), m.Content,
            citations, m.LatencyMs, m.ErrorCode, m.CreatedAt);

        if (m.Role == MessageRole.User)
            return dto with { FocusRepositoryIds = ParseFocus(m.FocusRepositoryIds) };

        var snapshot = RetrievalSnapshot.TryParse(m.RetrievalSnapshot);
        return snapshot is null ? dto : dto.WithSnapshot(snapshot);
    }

    private MessageDto WithSnapshot(RetrievalSnapshot s)
    {
        var focused = s.FocusRequested.ToHashSet();
        var fallback = s.Focus?.FallbackRepositoryIds.ToHashSet() ?? [];
        var outcomes = new Dictionary<Guid, SnapshotOutcome>();
        foreach (var o in s.Outcomes) outcomes.TryAdd(o.RepositoryId, o);

        // Scope order. A member with no recorded outcome (a snapshot written by some other version) still gets a row.
        var sources = s.Scope.Select(item =>
        {
            outcomes.TryGetValue(item.RepositoryId, out var o);
            return new SourceDto(item.RepositoryId, item.DisplayName, item.CommitSha ?? o?.CommitSha,
                focused.Contains(item.RepositoryId), fallback.Contains(item.RepositoryId),
                o?.Outcome ?? SnapshotOutcomes.Unknown, o?.Reason, o?.EvidenceCount, o?.LatencyMs);
        }).ToList();

        return this with
        {
            ExecutionStatus = s.ExecutionStatus,
            AnswerStatus = s.AnswerStatus,
            FallbackTriggered = s.Focus?.FallbackTriggered,
            FallbackReason = s.Focus?.FallbackReason,
            ScopeSnapshot = s.Scope.Select(i => new ScopeSnapshotDto(i.RepositoryId, i.DisplayName, i.CommitSha)).ToList(),
            FocusRepositoryIds = s.FocusRequested,
            Sources = sources,
        };
    }

    /// <summary>The Focus stored on a user message; null for messages that never stored one (older or single mode).</summary>
    private static IReadOnlyList<Guid>? ParseFocus(string? json)
    {
        if (string.IsNullOrEmpty(json)) return null;
        try
        {
            return JsonSerializer.Deserialize<List<Guid>>(json, Json);
        }
        catch (JsonException)
        {
            return null;
        }
    }

    public static string SerializeFocus(IReadOnlyList<Guid> focus) => JsonSerializer.Serialize(focus, Json);
}

/// <summary>The two rows created by one question. On a failed turn the assistant message carries only an error code.</summary>
public record AskResultDto(MessageDto UserMessage, MessageDto AssistantMessage);
