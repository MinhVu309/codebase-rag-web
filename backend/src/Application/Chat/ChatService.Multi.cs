using Application.Common;
using Application.Rag;
using Application.Repositories;
using Domain.Entities;
using Domain.Enums;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Logging;

namespace Application.Chat;

// The multi-repository question flow (D40, RAG_QUERY_API=multi). The single-index flow stays in ChatService.cs untouched.
public partial class ChatService
{
    /// <summary>A Scope member with what the question flow needs. <c>IndexId</c> never leaves this layer.</summary>
    private sealed record ScopeMember(Guid RepositoryId, string RepoUrl, IndexStatus Status, string? IndexId, string? CommitSha)
    {
        /// <summary>Only a ready repository with an index can be handed to RAG.</summary>
        public bool Sendable => Status == IndexStatus.Ready && !string.IsNullOrEmpty(IndexId);

        public string DisplayName => GitHubRepoUrl.DisplayName(RepoUrl);
    }

    /// <summary>
    /// Asks one question over the conversation's Scope. Order: body validated by the caller (400) -> conversation is yours
    /// (404) -> every Focus id is in the Scope (400 FOCUS_NOT_IN_SCOPE, before any RAG call) -> Scope not empty (409
    /// NO_REPOSITORY_IN_SCOPE, nothing stored) -> members that are not ready are left out (Web outcome
    /// <c>unavailable/repository_not_ready</c>); none left: the turn is stored and 409 NO_REPOSITORY_IN_SCOPE -> RAG.
    /// A turn that really happened (answer, 502/503/504/500 from RAG) is always stored with its snapshot (H2); 401/422
    /// from RAG are configuration/bugs and are not. Nothing is retried.
    /// </summary>
    private async Task<AskResultDto> AskMultiAsync(Guid userId, Guid conversationId, AskRequest request, string question, int topK, CancellationToken ct)
    {
        var conversation = await FindOwnedConversationAsync(userId, conversationId, ct);
        var scope = await ReadAskScopeAsync(conversationId, ct);

        // Same message whether the id is in another Scope, another user's, or does not exist: nothing about it is revealed.
        var focusRequested = request.FocusRepositoryIds ?? [];
        var inScope = scope.Select(s => s.RepositoryId).ToHashSet();
        if (focusRequested.Any(f => !inScope.Contains(f)))
            throw new BadRequestException("Một hoặc nhiều repository trong focus không thuộc phạm vi của hội thoại.", ScopeErrorCodes.FocusNotInScope);

        if (scope.Count == 0)
            throw new ConflictException("Hội thoại chưa có repository nào. Hãy thêm một repository đã sẵn sàng rồi hỏi lại.",
                ScopeErrorCodes.NoRepositoryInScope);

        var askedAt = clock.GetUtcNow();
        var sendable = scope.Where(s => s.Sendable).ToList();

        if (sendable.Count == 0)
        {
            var snapshot = FailureSnapshot(askedAt, scope, focusRequested, [], ScopeErrorCodes.NoRepositoryInScope, null, Elapsed(askedAt));
            await SaveTurnAsync(conversation, question, askedAt, focusRequested, "", ScopeErrorCodes.NoRepositoryInScope, null, snapshot);
            throw new ConflictException("Chưa repository nào trong hội thoại sẵn sàng để hỏi. Chờ trạng thái 'ready' hoặc thêm repository khác.",
                ScopeErrorCodes.NoRepositoryInScope);
        }

        // Focus that cannot be searched is dropped before sending; if that leaves nothing, RAG gets no Focus at all and the
        // fallback is recorded as the Web's own decision.
        var sendableIds = sendable.Select(s => s.RepositoryId).ToHashSet();
        var focusSent = focusRequested.Where(sendableIds.Contains).ToList();
        var webFallback = focusRequested.Count > 0 && focusSent.Count == 0;

        var ragScope = sendable.Select(s => new RagMultiScopeItem(s.RepositoryId.ToString("D"), s.IndexId!, s.DisplayName)).ToList();
        RagMultiAnswer answer;
        RetrievalSnapshot success;
        List<CitationDto> citations;
        try
        {
            answer = await rag.QueryMultiAsync(question, ragScope,
                focusSent.Count == 0 ? null : focusSent.Select(f => f.ToString("D")).ToList(), topK, queryOptions, ct);
            (success, citations) = SuccessSnapshot(askedAt, scope, sendableIds, focusRequested, focusSent, webFallback, answer, Elapsed(askedAt));
        }
        catch (RagAllIndexesUnavailableException ex)
        {
            var snapshot = FailureSnapshot(askedAt, scope, focusRequested, ex.RepositoryOutcomes, ScopeErrorCodes.AllSourcesUnavailable,
                sendableIds, Elapsed(askedAt));
            await SaveTurnAsync(conversation, question, askedAt, focusRequested, "", ScopeErrorCodes.AllSourcesUnavailable, null, snapshot);
            await MarkLostIndexesAsync(snapshot);
            throw;
        }
        catch (RagException ex) when (IsRecordedFailure(ex.Kind) && ex.Kind != RagFailureKind.Unauthorized)
        {
            var snapshot = FailureSnapshot(askedAt, scope, focusRequested, [], ex.Code, sendableIds, Elapsed(askedAt));
            await SaveTurnAsync(conversation, question, askedAt, focusRequested, "", ex.Code, null, snapshot);
            throw;
        }

        // The answer already cost a RAG call: keep it even if the caller left.
        var (user, assistant) = await SaveTurnAsync(conversation, question, askedAt, focusRequested, answer.Answer, null,
            MessageDto.SerializeCitations(citations), success);
        await MarkLostIndexesAsync(success);

        logger.LogInformation(
            "Answered conversation {ConversationId} over {ScopeCount} repositories ({ExecutionStatus}/{AnswerStatus}) with {CitationCount} citations in {Ms}ms",
            conversationId, scope.Count, success.ExecutionStatus, success.AnswerStatus, citations.Count, assistant.LatencyMs);
        return new AskResultDto(MessageDto.From(user), MessageDto.From(assistant));
    }

    private async Task<List<ScopeMember>> ReadAskScopeAsync(Guid conversationId, CancellationToken ct) =>
        await db.ConversationRepositories.AsNoTracking()
            .Where(x => x.ConversationId == conversationId)
            .OrderBy(x => x.AddedAt).ThenBy(x => x.RepositoryId)
            .Select(x => new ScopeMember(x.RepositoryId, x.Repository.RepoUrl, x.Repository.Status, x.Repository.IndexId, x.Repository.CommitSha))
            .ToListAsync(ct);

    private int Elapsed(DateTimeOffset askedAt) => (int)Math.Max(0, (clock.GetUtcNow() - askedAt).TotalMilliseconds);

    /// <summary>
    /// Stores the user message (with the Focus as submitted, <c>[]</c> included) and the assistant message (answer or error
    /// code, citations, snapshot) in one save. The snapshot is written here and never touched again.
    /// </summary>
    private async Task<(Message User, Message Assistant)> SaveTurnAsync(
        Conversation conversation, string question, DateTimeOffset askedAt, IReadOnlyList<Guid> focusRequested,
        string content, string? errorCode, string? citationsJson, RetrievalSnapshot snapshot)
    {
        Message? assistant = null;
        var user = AddTurn(conversation, question, askedAt, u =>
        {
            assistant = AssistantAfter(u, conversation.Id, content);
            assistant.ErrorCode = errorCode;
            assistant.Citations = citationsJson;
            assistant.RetrievalSnapshot = snapshot.ToJson();
            assistant.LatencyMs = snapshot.LatencyMs ?? (int)(assistant.CreatedAt - askedAt).TotalMilliseconds;
            return assistant;
        });
        user.FocusRepositoryIds = MessageDto.SerializeFocus(focusRequested);
        await db.SaveChangesAsync(CancellationToken.None);
        return (user, assistant!);
    }

    // ---------------------------------------------------------------------------------------------
    // Snapshot construction
    // ---------------------------------------------------------------------------------------------

    private static List<SnapshotScopeItem> ScopeItems(IReadOnlyList<ScopeMember> scope) =>
        scope.Select(s => new SnapshotScopeItem
        {
            RepositoryId = s.RepositoryId,
            DisplayName = s.DisplayName,
            CommitSha = s.CommitSha,
            IndexId = s.IndexId,
            SentToRag = s.Sendable,
        }).ToList();

    /// <summary>A member that was never sent: the Web decided it is unavailable.</summary>
    private static SnapshotOutcome NotSentOutcome(ScopeMember s) => new()
    {
        RepositoryId = s.RepositoryId,
        IndexId = s.IndexId,
        CommitSha = s.CommitSha,
        Outcome = SnapshotOutcomes.Unavailable,
        Reason = SnapshotOutcomes.RepositoryNotReady,
        EvidenceCount = 0,
        Origin = SnapshotOrigin.Web,
    };

    /// <summary>A member that was sent, but whose fate is not known (the call failed, or RAG listed no outcome for it).</summary>
    private static SnapshotOutcome UnknownOutcome(ScopeMember s, string reason) => new()
    {
        RepositoryId = s.RepositoryId,
        IndexId = s.IndexId,
        CommitSha = s.CommitSha,
        Outcome = SnapshotOutcomes.Unknown,
        Reason = reason,
        Origin = SnapshotOrigin.Web,
    };

    private static SnapshotOutcome RagOutcome(ScopeMember s, RagRepositoryOutcome o) => new()
    {
        RepositoryId = s.RepositoryId,
        IndexId = s.IndexId,                       // what we sent; it is the Web's own record, not RAG's echo
        CommitSha = o.CommitSha ?? s.CommitSha,
        Outcome = o.Outcome,
        Reason = o.Reason,
        EvidenceCount = o.EvidenceCount,
        LatencyMs = o.LatencyMs,
        Origin = SnapshotOrigin.Rag,
    };

    /// <summary>
    /// Snapshot of a turn that failed. <paramref name="ragOutcomes"/> are those RAG reported (only the 503 carries any;
    /// ids we did not send are ignored, missing fields are filled from the Scope). Every other member that was sent is
    /// recorded as <c>unknown/request_failed</c> (origin web): the call failed, so nothing is known about it. Focus is
    /// left out because no retrieval happened.
    /// </summary>
    private static RetrievalSnapshot FailureSnapshot(
        DateTimeOffset askedAt, IReadOnlyList<ScopeMember> scope, IReadOnlyList<Guid> focusRequested,
        IReadOnlyList<RagRepositoryOutcome> ragOutcomes, string errorCode, IReadOnlySet<Guid>? sentIds, int latencyMs)
    {
        var reported = new Dictionary<Guid, RagRepositoryOutcome>();
        foreach (var o in ragOutcomes)
            if (Guid.TryParse(o.RepositoryId, out var id) && sentIds?.Contains(id) == true) reported.TryAdd(id, o);

        var outcomes = scope.Select(s =>
            !s.Sendable ? NotSentOutcome(s)
            : reported.TryGetValue(s.RepositoryId, out var o) ? RagOutcome(s, o)
            : UnknownOutcome(s, SnapshotOutcomes.RequestFailed)).ToList();

        return new RetrievalSnapshot
        {
            AskedAt = askedAt,
            Scope = ScopeItems(scope),
            FocusRequested = [.. focusRequested],
            FocusSent = [.. focusRequested.Where(f => scope.Any(s => s.RepositoryId == f && s.Sendable))],
            ErrorCode = errorCode,
            Outcomes = outcomes,
            LatencyMs = latencyMs,
        };
    }

    /// <summary>
    /// Snapshot and browser citations of a successful answer. RAG must stay inside what we sent: a repository id that is not a
    /// sent Scope member (in an outcome, the Focus or a citation) breaks the hard Scope boundary, so the answer is refused as
    /// <c>RAG_INVALID_RESPONSE</c> (and recorded like any other failed call) rather than shown.
    /// </summary>
    private static (RetrievalSnapshot Snapshot, List<CitationDto> Citations) SuccessSnapshot(
        DateTimeOffset askedAt, IReadOnlyList<ScopeMember> scope, IReadOnlySet<Guid> sentIds, IReadOnlyList<Guid> focusRequested,
        IReadOnlyList<Guid> focusSent, bool webFallback, RagMultiAnswer answer, int latencyMs)
    {
        var members = scope.ToDictionary(s => s.RepositoryId);

        Guid InSent(string id) =>
            Guid.TryParse(id, out var g) && sentIds.Contains(g)
                ? g
                : throw new RagException(RagFailureKind.InvalidResponse, RagErrorCodes.InvalidResponse,
                    upstreamMessage: "response names a repository that was not in the request");

        var reported = new Dictionary<Guid, RagRepositoryOutcome>();
        foreach (var o in answer.RepositoryOutcomes) reported.TryAdd(InSent(o.RepositoryId), o);

        var outcomes = scope.Select(s =>
            !s.Sendable ? NotSentOutcome(s)
            : reported.TryGetValue(s.RepositoryId, out var o) ? RagOutcome(s, o)
            : UnknownOutcome(s, SnapshotOutcomes.OutcomeMissing)).ToList();

        SnapshotFocus focus;
        if (webFallback)
        {
            // The user's Focus was entirely unavailable, so none was sent: whatever RAG searched is fallback by definition.
            focus = new SnapshotFocus
            {
                FallbackRepositoryIds = [.. outcomes.Where(o => o.Origin == SnapshotOrigin.Rag
                    && o.Outcome is RagMultiValues.SearchedWithEvidence or RagMultiValues.SearchedNoEvidence).Select(o => o.RepositoryId)],
                FallbackTriggered = true,
                FallbackReason = RagMultiValues.FocusedSourcesUnavailable,
                Origin = SnapshotOrigin.Web,
            };
        }
        else
        {
            focus = new SnapshotFocus
            {
                SearchedFocusRepositoryIds = [.. answer.Focus.SearchedFocusRepositoryIds.Select(InSent)],
                FallbackRepositoryIds = [.. answer.Focus.FallbackRepositoryIds.Select(InSent)],
                FallbackTriggered = answer.Focus.FallbackTriggered,
                FallbackReason = answer.Focus.FallbackReason,
                Origin = SnapshotOrigin.Rag,
            };
        }

        var citations = new List<CitationDto>();
        var provenance = new List<SnapshotCitation>();
        foreach (var c in answer.Citations)
        {
            var id = InSent(c.RepositoryId);
            var member = members[id];
            var commit = c.CommitSha ?? reported.GetValueOrDefault(id)?.CommitSha ?? member.CommitSha;
            citations.Add(new CitationDto(c.RefId, c.FilePath, c.Symbol, c.SymbolKind, c.StartLine, c.EndLine, c.Snippet, c.Score,
                id, commit, member.DisplayName));
            provenance.Add(new SnapshotCitation
            {
                RefId = c.RefId, RepositoryId = id, IndexId = member.IndexId, CommitSha = commit,
                FilePath = c.FilePath, StartLine = c.StartLine, EndLine = c.EndLine,
            });
        }

        var snapshot = new RetrievalSnapshot
        {
            AskedAt = askedAt,
            Scope = ScopeItems(scope),
            FocusRequested = [.. focusRequested],
            FocusSent = [.. focusSent],
            ExecutionStatus = answer.ExecutionStatus,
            AnswerStatus = answer.AnswerStatus,
            Focus = focus,
            Outcomes = outcomes,
            Citations = provenance,
            LatencyMs = answer.LatencyMs ?? latencyMs,
        };
        return (snapshot, citations);
    }

    /// <summary>
    /// RAG says a repository's index is gone (<c>unavailable/index_not_found</c>): it can never answer again, so it is marked
    /// Failed/INDEX_NOT_FOUND exactly as the single-index flow does. A direct UPDATE, so a repository deleted in the
    /// meantime is simply skipped. Runs after the turn is stored; the snapshot keeps the outcome as it was.
    /// </summary>
    private async Task MarkLostIndexesAsync(RetrievalSnapshot snapshot)
    {
        var lost = snapshot.Outcomes
            .Where(o => o.Origin == SnapshotOrigin.Rag && o.Outcome == RagMultiValues.Unavailable && o.Reason == RagMultiValues.IndexNotFound)
            .Select(o => o.RepositoryId)
            .ToList();
        if (lost.Count == 0) return;

        var now = clock.GetUtcNow();
        await db.Repositories.Where(r => lost.Contains(r.Id))
            .ExecuteUpdateAsync(u => u
                .SetProperty(r => r.Status, IndexStatus.Failed)
                .SetProperty(r => r.ErrorCode, RagErrorCodes.IndexNotFound)
                .SetProperty(r => r.UpdatedAt, now), CancellationToken.None);
    }
}
