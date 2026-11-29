using System.Text.Json;
using Application.Chat;
using Domain.Entities;
using Domain.Enums;

namespace Application.Tests;

/// <summary>D40 question rules that need no database: Focus validation, snapshot reading and the browser projection.</summary>
public class MultiQueryRulesTests
{
    private static readonly Guid A = Guid.Parse("aaaaaaaa-0000-0000-0000-000000000001");
    private static readonly Guid B = Guid.Parse("bbbbbbbb-0000-0000-0000-000000000002");
    private static readonly Guid C = Guid.Parse("cccccccc-0000-0000-0000-000000000003");

    private static AskRequestValidator Multi(int max = 5) => new(new ConversationScopeSettings(max, true, MultiQuery: true));

    // ---------- validator ----------

    [Fact]
    public void Focus_Is_Optional_And_May_Be_Empty()
    {
        Assert.True(Multi().Validate(new AskRequest("q", null)).IsValid);
        Assert.True(Multi().Validate(new AskRequest("q", null, [])).IsValid);
        Assert.True(Multi().Validate(new AskRequest("q", null, [A, B])).IsValid);
    }

    [Fact]
    public void Duplicate_Focus_Ids_Are_Invalid_With_The_Invalid_Request_Code()
    {
        var result = Multi().Validate(new AskRequest("q", null, [A, B, A]));

        var error = Assert.Single(result.Errors);
        Assert.Equal("FocusRepositoryIds", error.PropertyName);
        Assert.Equal("INVALID_REQUEST", error.ErrorCode);
    }

    [Theory]
    [InlineData(2, 2, true)]
    [InlineData(2, 3, false)]
    [InlineData(5, 5, true)]
    [InlineData(5, 6, false)]
    public void Focus_Has_At_Most_The_Scope_Cap_Items(int max, int count, bool valid)
    {
        var ids = Enumerable.Range(1, count).Select(i => new Guid(i, 0, 0, [0, 0, 0, 0, 0, 0, 0, 1])).ToList();

        var result = Multi(max).Validate(new AskRequest("q", null, ids));

        Assert.Equal(valid, result.IsValid);
        if (!valid) Assert.Equal("INVALID_REQUEST", Assert.Single(result.Errors).ErrorCode);
    }

    [Fact]
    public void In_Single_Mode_Focus_Is_Ignored_Not_Validated()
    {
        var single = new AskRequestValidator(new ConversationScopeSettings(5, false));
        var plain = new AskRequestValidator();

        Assert.True(single.Validate(new AskRequest("q", null, [A, A, A, A, A, A, A])).IsValid);
        Assert.True(plain.Validate(new AskRequest("q", null, [A, A])).IsValid);
    }

    [Fact]
    public void The_Other_Ask_Rules_Still_Apply_In_Multi_Mode()
    {
        Assert.False(Multi().Validate(new AskRequest("", null)).IsValid);
        Assert.False(Multi().Validate(new AskRequest("q", 21)).IsValid);
    }

    // ---------- snapshot ----------

    private static RetrievalSnapshot Sample() => new()
    {
        AskedAt = DateTimeOffset.Parse("2026-11-29T10:00:00Z"),
        Scope = [new() { RepositoryId = A, DisplayName = "o/a", CommitSha = "abc", IndexId = "idx_a", SentToRag = true }],
        FocusRequested = [A],
        FocusSent = [A],
        ExecutionStatus = "completed",
        AnswerStatus = "answered",
        Focus = new() { SearchedFocusRepositoryIds = [A], Origin = SnapshotOrigin.Rag },
        Outcomes = [new() { RepositoryId = A, IndexId = "idx_a", Outcome = "searched_with_evidence", EvidenceCount = 2 }],
        Citations = [new() { RefId = 1, RepositoryId = A, IndexId = "idx_a", FilePath = "x.py", StartLine = 1, EndLine = 2 }],
        LatencyMs = 10,
    };

    [Fact]
    public void A_Snapshot_Round_Trips_In_Version_1_Camel_Case()
    {
        var json = Sample().ToJson();

        using var doc = JsonDocument.Parse(json);
        var root = doc.RootElement;
        Assert.Equal(1, root.GetProperty("schemaVersion").GetInt32());
        foreach (var name in new[] { "askedAt", "scope", "focusRequested", "focusSent", "executionStatus", "answerStatus", "errorCode",
                     "focus", "outcomes", "citations", "latencyMs" })
            Assert.True(root.TryGetProperty(name, out _), name);
        Assert.Equal("idx_a", root.GetProperty("scope")[0].GetProperty("indexId").GetString());

        Assert.Equal(Sample(), RetrievalSnapshot.TryParse(json), new SnapshotComparer());
    }

    [Fact]
    public void A_Snapshot_With_Missing_Or_Null_Fields_And_Unknown_Ones_Still_Reads()
    {
        var parsed = RetrievalSnapshot.TryParse("""
            {"schemaVersion":7,"somethingNew":{"a":1},"scope":[{"repositoryId":"aaaaaaaa-0000-0000-0000-000000000001","displayName":"o/a"}],
             "focusRequested":null,"outcomes":null,"focus":{"fallbackTriggered":true,"fallbackRepositoryIds":null}}
            """);

        Assert.NotNull(parsed);
        Assert.Equal(7, parsed.SchemaVersion);
        Assert.Equal("o/a", Assert.Single(parsed.Scope).DisplayName);
        Assert.Empty(parsed.FocusRequested);
        Assert.Empty(parsed.FocusSent);
        Assert.Empty(parsed.Outcomes);
        Assert.Empty(parsed.Citations);
        Assert.Null(parsed.ExecutionStatus);
        Assert.True(parsed.Focus!.FallbackTriggered);
        Assert.Empty(parsed.Focus.FallbackRepositoryIds);
        Assert.Equal(SnapshotOrigin.Rag, parsed.Focus.Origin);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("   ")]
    [InlineData("not json")]
    [InlineData("null")]
    [InlineData("[1,2]")]
    public void Text_That_Is_Not_A_Snapshot_Reads_As_Null(string? json) =>
        Assert.Null(RetrievalSnapshot.TryParse(json));

    // ---------- browser projection ----------

    private static Message Assistant(RetrievalSnapshot? snapshot, string? citations = null) => new()
    {
        Id = Guid.NewGuid(),
        ConversationId = Guid.NewGuid(),
        Role = MessageRole.Assistant,
        Content = "answer",
        Citations = citations,
        RetrievalSnapshot = snapshot?.ToJson(),
        CreatedAt = DateTimeOffset.UtcNow,
    };

    [Fact]
    public void An_Old_Or_Single_Message_Has_No_D40_Fields()
    {
        foreach (var role in new[] { MessageRole.User, MessageRole.Assistant })
        {
            var dto = MessageDto.From(new Message { Id = Guid.NewGuid(), Role = role, Content = "x", CreatedAt = DateTimeOffset.UtcNow });

            Assert.Null(dto.ExecutionStatus);
            Assert.Null(dto.AnswerStatus);
            Assert.Null(dto.FallbackTriggered);
            Assert.Null(dto.FallbackReason);
            Assert.Null(dto.ScopeSnapshot);
            Assert.Null(dto.FocusRepositoryIds);
            Assert.Null(dto.Sources);
        }
    }

    [Fact]
    public void A_User_Message_Carries_Only_Its_Focus()
    {
        var dto = MessageDto.From(new Message
        {
            Id = Guid.NewGuid(), Role = MessageRole.User, Content = "q", CreatedAt = DateTimeOffset.UtcNow,
            FocusRepositoryIds = MessageDto.SerializeFocus([A, B]),
        });
        var empty = MessageDto.From(new Message
        {
            Id = Guid.NewGuid(), Role = MessageRole.User, Content = "q", CreatedAt = DateTimeOffset.UtcNow,
            FocusRepositoryIds = MessageDto.SerializeFocus([]),
        });

        Assert.Equal([A, B], dto.FocusRepositoryIds);
        Assert.Empty(empty.FocusRepositoryIds!);
        Assert.Null(dto.Sources);
        Assert.Null(dto.ScopeSnapshot);
        Assert.Null(dto.ExecutionStatus);
    }

    [Fact]
    public void Sources_Follow_Scope_Order_And_Flag_Focus_And_Fallback()
    {
        var snapshot = new RetrievalSnapshot
        {
            Scope =
            [
                new() { RepositoryId = B, DisplayName = "o/b", CommitSha = "bbb", IndexId = "idx_b", SentToRag = true },
                new() { RepositoryId = A, DisplayName = "o/a", CommitSha = "aaa", IndexId = "idx_a", SentToRag = true },
                new() { RepositoryId = C, DisplayName = "o/c", SentToRag = false },
            ],
            FocusRequested = [A],
            FocusSent = [A],
            ExecutionStatus = "partial",
            AnswerStatus = "answered",
            Focus = new() { SearchedFocusRepositoryIds = [A], FallbackRepositoryIds = [B], FallbackTriggered = true, FallbackReason = "focused_evidence_insufficient" },
            Outcomes =
            [
                new() { RepositoryId = A, IndexId = "idx_a", CommitSha = "aaa", Outcome = "searched_with_evidence", EvidenceCount = 2, LatencyMs = 38 },
                new() { RepositoryId = B, IndexId = "idx_b", CommitSha = "bbb", Outcome = "searched_no_evidence", EvidenceCount = 0, LatencyMs = 40 },
                new() { RepositoryId = C, Outcome = "unavailable", Reason = "repository_not_ready", EvidenceCount = 0, Origin = SnapshotOrigin.Web },
            ],
        };

        var dto = MessageDto.From(Assistant(snapshot));

        Assert.Equal("partial", dto.ExecutionStatus);
        Assert.Equal("answered", dto.AnswerStatus);
        Assert.True(dto.FallbackTriggered);
        Assert.Equal("focused_evidence_insufficient", dto.FallbackReason);
        Assert.Equal([A], dto.FocusRepositoryIds);
        Assert.Equal([B, A, C], dto.ScopeSnapshot!.Select(s => s.RepositoryId));
        Assert.Equal([B, A, C], dto.Sources!.Select(s => s.RepositoryId));

        var (b, a, c) = (dto.Sources![0], dto.Sources[1], dto.Sources[2]);
        Assert.Equal(new SourceDto(A, "o/a", "aaa", true, false, "searched_with_evidence", null, 2, 38), a);
        Assert.Equal(new SourceDto(B, "o/b", "bbb", false, true, "searched_no_evidence", null, 0, 40), b);
        Assert.Equal(new SourceDto(C, "o/c", null, false, false, "unavailable", "repository_not_ready", 0, null), c);
    }

    [Fact]
    public void A_Failed_Turn_Has_Sources_But_No_Status_Or_Fallback()
    {
        var snapshot = new RetrievalSnapshot
        {
            Scope = [new() { RepositoryId = A, DisplayName = "o/a", SentToRag = true }],
            FocusRequested = [],
            ErrorCode = "TIMEOUT",
            Outcomes = [new() { RepositoryId = A, Outcome = "unknown", Reason = "request_failed", Origin = SnapshotOrigin.Web }],
        };

        var dto = MessageDto.From(Assistant(snapshot));

        Assert.Null(dto.ExecutionStatus);
        Assert.Null(dto.AnswerStatus);
        Assert.Null(dto.FallbackTriggered);
        Assert.Empty(dto.FocusRepositoryIds!);
        var source = Assert.Single(dto.Sources!);
        Assert.Equal("unknown", source.Outcome);
        Assert.Equal("request_failed", source.Reason);
        Assert.Null(source.EvidenceCount);
    }

    [Fact]
    public void A_Scope_Member_Without_An_Outcome_Still_Gets_A_Row_And_A_Corrupt_Snapshot_Is_Ignored()
    {
        var snapshot = new RetrievalSnapshot { Scope = [new() { RepositoryId = A, DisplayName = "o/a" }] };
        Assert.Equal("unknown", Assert.Single(MessageDto.From(Assistant(snapshot)).Sources!).Outcome);

        var corrupt = Assistant(null);
        corrupt.RetrievalSnapshot = "{ broken";
        Assert.Null(MessageDto.From(corrupt).Sources);
    }

    [Fact]
    public void The_Browser_Dto_Never_Serializes_An_Index_Id()
    {
        var snapshot = Sample();
        var citations = MessageDto.SerializeCitations([new CitationDto(1, "x.py", null, null, 1, 2, "s", 0.5, A, "abc", "o/a")]);

        var json = JsonSerializer.Serialize(MessageDto.From(Assistant(snapshot, citations)), new JsonSerializerOptions(JsonSerializerDefaults.Web));

        Assert.DoesNotContain("idx_a", json);
        Assert.DoesNotContain("indexId", json, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("index_id", json, StringComparison.OrdinalIgnoreCase);
        Assert.Contains("\"displayName\":\"o/a\"", json);
    }

    /// <summary>Records compare their lists by reference; compare by the JSON they produce instead.</summary>
    private sealed class SnapshotComparer : IEqualityComparer<RetrievalSnapshot?>
    {
        public bool Equals(RetrievalSnapshot? x, RetrievalSnapshot? y) => x?.ToJson() == y?.ToJson();
        public int GetHashCode(RetrievalSnapshot? obj) => obj?.ToJson().GetHashCode() ?? 0;
    }
}
