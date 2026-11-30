using System.Text.Json;

namespace Application.Chat;

/// <summary>
/// The execution snapshot of one multi-repository question (D40, H2), stored as jsonb on the assistant message and read
/// only by the backend (the browser gets <see cref="MessageDto"/>, a projection of it). It is written once, when the turn
/// is saved, and never updated: removing a repository from the Scope or deleting it must not change history, and the
/// snapshot has no foreign key to anything. It carries <c>indexId</c> (traceability, DB only): it must never reach a DTO.
/// <para>
/// Version 1, camelCase. Reading is forgiving: a missing field takes its default, an unknown field is ignored, and
/// <see cref="TryParse"/> returns null for text that is not a snapshot at all.
/// </para>
/// </summary>
public sealed record RetrievalSnapshot
{
    public const int CurrentVersion = 1;

    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public int SchemaVersion { get; init; } = CurrentVersion;
    public DateTimeOffset AskedAt { get; init; }

    /// <summary>Every Scope member at send time, in Scope order, whether or not it was sent to RAG.</summary>
    public List<SnapshotScopeItem> Scope { get; init; } = [];

    /// <summary>Focus exactly as the user chose it (empty = whole Scope).</summary>
    public List<Guid> FocusRequested { get; init; } = [];

    /// <summary>Focus actually sent to RAG: <see cref="FocusRequested"/> minus members that could not be sent.</summary>
    public List<Guid> FocusSent { get; init; } = [];

    /// <summary>"completed" | "partial" from RAG; null when the turn failed.</summary>
    public string? ExecutionStatus { get; init; }

    /// <summary>"answered" | "no_evidence" from RAG; null when the turn failed.</summary>
    public string? AnswerStatus { get; init; }

    /// <summary>Set when the turn failed (the same code the message carries); null on success.</summary>
    public string? ErrorCode { get; init; }

    /// <summary>Null when the turn failed: there is no retrieval to describe.</summary>
    public SnapshotFocus? Focus { get; init; }

    public List<SnapshotOutcome> Outcomes { get; init; } = [];
    public List<SnapshotCitation> Citations { get; init; } = [];
    public int? LatencyMs { get; init; }

    public string ToJson() => JsonSerializer.Serialize(this, Json);

    /// <summary>The snapshot in <paramref name="json"/>, or null if it is empty or unreadable. Null lists become empty.</summary>
    public static RetrievalSnapshot? TryParse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json)) return null;
        try
        {
            var s = JsonSerializer.Deserialize<RetrievalSnapshot>(json, Json);
            if (s is null) return null;
            return s with
            {
                Scope = s.Scope ?? [],
                FocusRequested = s.FocusRequested ?? [],
                FocusSent = s.FocusSent ?? [],
                Outcomes = s.Outcomes ?? [],
                Citations = s.Citations ?? [],
                Focus = s.Focus is null ? null : s.Focus with
                {
                    SearchedFocusRepositoryIds = s.Focus.SearchedFocusRepositoryIds ?? [],
                    FallbackRepositoryIds = s.Focus.FallbackRepositoryIds ?? [],
                },
            };
        }
        catch (JsonException)
        {
            return null;
        }
    }
}

/// <param name="SentToRag">False for a member that was not ready (or had no index) and so was left out of the RAG request.</param>
public sealed record SnapshotScopeItem
{
    public Guid RepositoryId { get; init; }
    public string DisplayName { get; init; } = "";
    public string? CommitSha { get; init; }
    public string? IndexId { get; init; }
    public bool SentToRag { get; init; }
}

/// <summary>How Focus was applied. <c>Origin</c> says who decided: "rag" (RAG fell back) or "web" (Focus was dropped before sending).</summary>
public sealed record SnapshotFocus
{
    public List<Guid> SearchedFocusRepositoryIds { get; init; } = [];
    public List<Guid> FallbackRepositoryIds { get; init; } = [];
    public bool FallbackTriggered { get; init; }
    public string? FallbackReason { get; init; }
    public string Origin { get; init; } = SnapshotOrigin.Rag;
}

/// <summary>
/// What happened to one Scope member. Outcome/reason are RAG's vocabulary (Contract v2 section 4.5) when <c>Origin</c> is
/// "rag"; "web" outcomes are <c>unavailable</c> + <c>repository_not_ready</c> / <c>repository_deleted</c>, or
/// <c>unknown</c> + <c>request_failed</c> when the RAG call itself failed so nothing is known about the member.
/// </summary>
public sealed record SnapshotOutcome
{
    public Guid RepositoryId { get; init; }
    public string? IndexId { get; init; }
    public string? CommitSha { get; init; }
    public string Outcome { get; init; } = SnapshotOutcomes.Unknown;
    public string? Reason { get; init; }
    public int? EvidenceCount { get; init; }
    public int? LatencyMs { get; init; }
    public string Origin { get; init; } = SnapshotOrigin.Rag;
}

/// <summary>Provenance of one citation. The snippet and score live in the message's citation snapshot, not here.</summary>
public sealed record SnapshotCitation
{
    public int RefId { get; init; }
    public Guid RepositoryId { get; init; }
    public string? IndexId { get; init; }
    public string? CommitSha { get; init; }
    public string FilePath { get; init; } = "";
    public int StartLine { get; init; }
    public int EndLine { get; init; }
}

public static class SnapshotOrigin
{
    public const string Rag = "rag";
    public const string Web = "web";
}

/// <summary>Outcome and reason values the Web Backend itself writes (RAG's are in <c>RagMultiValues</c>).</summary>
public static class SnapshotOutcomes
{
    public const string Unavailable = "unavailable";

    /// <summary>The RAG call failed (timeout, 5xx, ...): nothing is known about this member.</summary>
    public const string Unknown = "unknown";

    public const string RepositoryNotReady = "repository_not_ready";
    public const string RepositoryDeleted = "repository_deleted";
    public const string RequestFailed = "request_failed";

    /// <summary>RAG answered but listed no outcome for a repository we sent.</summary>
    public const string OutcomeMissing = "outcome_missing";
}
