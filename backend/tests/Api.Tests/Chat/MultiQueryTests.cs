using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using Api.Tests.Projects;
using Application.Chat;
using Application.Projects;
using Application.Rag;
using Application.Repositories;
using Domain.Enums;
using Infrastructure.Persistence;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using static Api.Tests.Security.SecurityTestSupport;

namespace Api.Tests.Chat;

/// <summary>
/// The multi-repository question flow (D40, RAG_QUERY_API=multi): request building, Focus rules, Scope states, the stored
/// snapshot (H2) and the browser DTO. Most tests use <see cref="RecordingRagClient"/> to see exactly what is sent to RAG;
/// the scenario tests run against the real API with RAG_MODE=fake.
/// </summary>
[Collection(ApiCollection.Name)]
public class MultiQueryTests(ApiFactory factory)
{
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);
    private int _repoCounter;

    private record Problem(int Status, string? Title, string? Detail, string? Code, Dictionary<string, string[]>? Errors);

    private static async Task<Problem> ProblemOf(HttpResponseMessage r) => (await r.Content.ReadFromJsonAsync<Problem>(Web))!;

    private sealed class Env(WebApplicationFactory<Program> app, RecordingRagClient? rag, AuthTestClient client, Guid projectId)
    {
        public WebApplicationFactory<Program> App { get; } = app;
        public RecordingRagClient Rag { get; } = rag!;
        public bool IsFake { get; } = rag is null;
        public AuthTestClient Client { get; } = client;
        public Guid ProjectId { get; } = projectId;
    }

    /// <summary>A scoped conversation: its id and the repositories in its Scope, in Scope order.</summary>
    private sealed record Chat(Guid ConversationId, List<Guid> Repos);

    private async Task<Env> NewEnvAsync(bool fake = false, params (string Key, string? Value)[] settings)
    {
        var rag = fake ? null : new RecordingRagClient();
        var all = settings.Prepend(("RAG_QUERY_API", "multi")).ToArray();
        var app = factory.With(rag, all);
        var client = await AuthTestClient.NewUserAsync(app);
        var project = (await (await client.PostAsync("/api/projects", new { name = "p" })).Content.ReadFromJsonAsync<ProjectDetailDto>())!;
        return new Env(app, rag, client, project.Id);
    }

    private async Task<Guid> ImportAsync(Env env, bool ready = true, AuthTestClient? as_ = null, Guid? projectId = null)
    {
        var client = as_ ?? env.Client;
        var n = Interlocked.Increment(ref _repoCounter);
        var response = await client.PostAsync($"/api/projects/{projectId ?? env.ProjectId}/repositories", new { repoUrl = $"https://github.com/octo/mq-{n}" });
        Assert.Equal(HttpStatusCode.Accepted, response.StatusCode);
        var repo = (await response.Content.ReadFromJsonAsync<RepositoryDto>())!;
        if (!ready) return repo.Id;

        if (env.IsFake)
        {
            for (var i = 0; i < 10; i++)
            {
                var polled = (await (await client.GetAsync($"/api/repositories/{repo.Id}")).Content.ReadFromJsonAsync<RepositoryDto>())!;
                if (polled.Status == "ready") return repo.Id;
            }
            Assert.Fail("the fake index never became ready");
        }
        env.Rag.OnGet = RecordingRagClient.Ready;
        Assert.Equal(HttpStatusCode.OK, (await client.GetAsync($"/api/repositories/{repo.Id}")).StatusCode);
        env.Rag.OnGet = null;
        return repo.Id;
    }

    /// <summary>A conversation whose Scope holds <paramref name="count"/> ready repositories.</summary>
    private async Task<Chat> NewChatAsync(Env env, int count = 2)
    {
        var repos = new List<Guid>();
        for (var i = 0; i < count; i++) repos.Add(await ImportAsync(env));

        var created = await env.Client.PostAsync($"/api/projects/{env.ProjectId}/conversations", new { title = "t", initialRepositoryId = repos[0] });
        Assert.Equal(HttpStatusCode.Created, created.StatusCode);
        var id = (await created.Content.ReadFromJsonAsync<ConversationDto>())!.Id;
        foreach (var repo in repos.Skip(1))
            Assert.Equal(HttpStatusCode.OK, (await env.Client.PostAsync($"/api/conversations/{id}/repositories", new { repositoryId = repo })).StatusCode);
        return new Chat(id, repos);
    }

    private static Task<HttpResponseMessage> AskAsync(Env env, Guid conversationId, string question = "where is it?",
        IEnumerable<Guid>? focus = null, int? topK = null, AuthTestClient? as_ = null) =>
        (as_ ?? env.Client).PostAsync($"/api/conversations/{conversationId}/messages",
            new { question, topK, focusRepositoryIds = focus?.ToList() });

    private static async Task<JsonElement> Json(HttpResponseMessage r) => await r.Content.ReadFromJsonAsync<JsonElement>();

    private static async Task<List<JsonElement>> HistoryAsync(Env env, Guid conversationId)
    {
        var response = await env.Client.GetAsync($"/api/conversations/{conversationId}/messages");
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        return (await response.Content.ReadFromJsonAsync<List<JsonElement>>())!;
    }

    private static async Task<T> InDb<T>(WebApplicationFactory<Program> app, Func<AppDbContext, Task<T>> query)
    {
        using var scope = app.Services.CreateScope();
        return await query(scope.ServiceProvider.GetRequiredService<AppDbContext>());
    }

    private static Task<List<Domain.Entities.Message>> MessagesInDb(Env env, Guid conversationId) =>
        InDb(env.App, db => db.Messages.AsNoTracking().Where(m => m.ConversationId == conversationId).OrderBy(m => m.CreatedAt).ToListAsync());

    private static async Task<RetrievalSnapshot> SnapshotInDb(Env env, Guid conversationId)
    {
        var assistant = (await MessagesInDb(env, conversationId)).Last(m => m.Role == MessageRole.Assistant);
        return RetrievalSnapshot.TryParse(assistant.RetrievalSnapshot) ?? throw new Xunit.Sdk.XunitException("no snapshot stored");
    }

    private static Task<Dictionary<Guid, string?>> IndexIdsInDb(Env env) =>
        InDb(env.App, async db => await db.Repositories.AsNoTracking().ToDictionaryAsync(r => r.Id, r => r.IndexId));

    private static Task SetStatusAsync(Env env, Guid repositoryId, IndexStatus status) =>
        InDb(env.App, db => db.Repositories.Where(r => r.Id == repositoryId).ExecuteUpdateAsync(u => u.SetProperty(r => r.Status, status)));

    private static string D(Guid id) => id.ToString("D");

    private static string[] SourceNames(JsonElement message) =>
        message.GetProperty("sources").EnumerateArray().Select(s => s.GetProperty("outcome").GetString()!).ToArray();

    // =========================================================================================================
    // single mode is unchanged
    // =========================================================================================================

    [Fact]
    public async Task Single_Mode_Ignores_Focus_Never_Calls_Multi_And_Leaves_The_D40_Fields_Null()
    {
        var rag = new RecordingRagClient();
        using var app = factory.With(rag); // RAG_QUERY_API unset = single
        var s = await NewUserWithConversationAsync(app, rag);

        var response = await s.Client.PostAsync($"/api/conversations/{s.ConversationId}/messages",
            new { question = "where?", focusRepositoryIds = new[] { Guid.NewGuid(), Guid.NewGuid() } });
        var again = await s.Client.PostAsync($"/api/conversations/{s.ConversationId}/messages",
            new { question = "again?", focusRepositoryIds = new[] { s.RepositoryId, s.RepositoryId } });

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        Assert.Equal(HttpStatusCode.Created, again.StatusCode); // duplicates are not even validated in single mode
        Assert.Equal(2, rag.Queries.Count);
        Assert.Empty(rag.MultiQueries);

        var body = await Json(response);
        foreach (var message in new[] { body.GetProperty("userMessage"), body.GetProperty("assistantMessage") })
            foreach (var field in new[] { "executionStatus", "answerStatus", "fallbackTriggered", "fallbackReason", "scopeSnapshot", "focusRepositoryIds", "sources" })
                Assert.Equal(JsonValueKind.Null, message.GetProperty(field).ValueKind);
        Assert.Equal(JsonValueKind.Null, body.GetProperty("assistantMessage").GetProperty("citations")[0].GetProperty("displayName").ValueKind);
    }

    // =========================================================================================================
    // success
    // =========================================================================================================

    [Fact]
    public async Task Without_Focus_The_Whole_Scope_Is_Sent_With_Server_Side_Index_Ids_And_The_Dto_Describes_It()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        var indexIds = await IndexIdsInDb(env);

        var response = await AskAsync(env, chat.ConversationId, "where is the handler?");

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var call = Assert.Single(env.Rag.MultiQueries);
        Assert.Equal("where is the handler?", call.Question);
        Assert.Equal(ChatRules.DefaultTopK, call.TopK);
        Assert.Null(call.Focus);
        Assert.Equal(chat.Repos.Select(D), call.Scope.Select(s => s.RepositoryId));
        Assert.Equal(chat.Repos.Select(r => indexIds[r]), call.Scope.Select(s => s.IndexId));
        Assert.All(call.Scope, s => Assert.StartsWith("octo/mq-", s.DisplayName));
        Assert.Empty(env.Rag.Queries); // the single-index endpoint is not used

        var body = await Json(response);
        var user = body.GetProperty("userMessage");
        var assistant = body.GetProperty("assistantMessage");
        Assert.Equal(0, user.GetProperty("focusRepositoryIds").GetArrayLength()); // "[]": all Scope, as submitted
        Assert.Equal(JsonValueKind.Null, user.GetProperty("sources").ValueKind);
        Assert.Equal("completed", assistant.GetProperty("executionStatus").GetString());
        Assert.Equal("answered", assistant.GetProperty("answerStatus").GetString());
        Assert.False(assistant.GetProperty("fallbackTriggered").GetBoolean());
        Assert.Equal(JsonValueKind.Null, assistant.GetProperty("fallbackReason").ValueKind);
        Assert.Equal("Canned multi answer [1].", assistant.GetProperty("content").GetString());
        Assert.Equal(chat.Repos, assistant.GetProperty("scopeSnapshot").EnumerateArray().Select(e => e.GetProperty("repositoryId").GetGuid()));
        Assert.Equal(chat.Repos, assistant.GetProperty("sources").EnumerateArray().Select(e => e.GetProperty("repositoryId").GetGuid()));
        Assert.Equal(["searched_with_evidence", "searched_no_evidence"], SourceNames(assistant));
        Assert.All(assistant.GetProperty("sources").EnumerateArray(), s => Assert.False(s.GetProperty("focused").GetBoolean()));

        var citation = Assert.Single(assistant.GetProperty("citations").EnumerateArray());
        Assert.Equal(chat.Repos[0], citation.GetProperty("repositoryId").GetGuid());
        Assert.StartsWith("octo/mq-", citation.GetProperty("displayName").GetString());
        Assert.Equal("abc123", citation.GetProperty("commitSha").GetString());
        Assert.Equal("src/Foo.cs", citation.GetProperty("filePath").GetString());
    }

    [Fact]
    public async Task One_Focus_Repository_Is_Sent_As_Focus_And_Stored_As_Submitted()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 3);

        var response = await AskAsync(env, chat.ConversationId, focus: [chat.Repos[1]], topK: 3);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var call = Assert.Single(env.Rag.MultiQueries);
        Assert.Equal([D(chat.Repos[1])], call.Focus);
        Assert.Equal(3, call.TopK);
        Assert.Equal(3, call.Scope.Count);

        var body = await Json(response);
        Assert.Equal([chat.Repos[1]], body.GetProperty("userMessage").GetProperty("focusRepositoryIds").EnumerateArray().Select(e => e.GetGuid()));
        var assistant = body.GetProperty("assistantMessage");
        Assert.Equal([chat.Repos[1]], assistant.GetProperty("focusRepositoryIds").EnumerateArray().Select(e => e.GetGuid()));
        Assert.Equal([false, true, false], assistant.GetProperty("sources").EnumerateArray().Select(s => s.GetProperty("focused").GetBoolean()));
    }

    [Fact]
    public async Task Two_Focus_Repositories_Are_Sent_In_The_Order_Given()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 3);

        var response = await AskAsync(env, chat.ConversationId, focus: [chat.Repos[2], chat.Repos[0]]);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        Assert.Equal([D(chat.Repos[2]), D(chat.Repos[0])], Assert.Single(env.Rag.MultiQueries).Focus);
        var stored = await SnapshotInDb(env, chat.ConversationId);
        Assert.Equal([chat.Repos[2], chat.Repos[0]], stored.FocusRequested);
        Assert.Equal([chat.Repos[2], chat.Repos[0]], stored.FocusSent);
    }

    [Fact]
    public async Task An_Explicit_Empty_Focus_Is_Not_Sent_And_Is_Stored_As_Empty()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);

        await AskAsync(env, chat.ConversationId, focus: []);

        Assert.Null(Assert.Single(env.Rag.MultiQueries).Focus);
        var user = (await MessagesInDb(env, chat.ConversationId)).Single(m => m.Role == MessageRole.User);
        Assert.Equal("[]", user.FocusRepositoryIds);
    }

    [Fact]
    public async Task The_Stored_Snapshot_Is_Version_1_And_Has_Every_Field_Of_The_Contract()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        var indexIds = await IndexIdsInDb(env);
        await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0]]);

        var assistant = (await MessagesInDb(env, chat.ConversationId)).Single(m => m.Role == MessageRole.Assistant);
        using var doc = JsonDocument.Parse(assistant.RetrievalSnapshot!);
        var root = doc.RootElement;

        Assert.Equal(1, root.GetProperty("schemaVersion").GetInt32());
        foreach (var name in new[] { "askedAt", "scope", "focusRequested", "focusSent", "executionStatus", "answerStatus", "errorCode", "focus", "outcomes", "citations", "latencyMs" })
            Assert.True(root.TryGetProperty(name, out _), name);

        var scope = root.GetProperty("scope")[0];
        Assert.Equal(chat.Repos[0], scope.GetProperty("repositoryId").GetGuid());
        Assert.Equal(indexIds[chat.Repos[0]], scope.GetProperty("indexId").GetString()); // the index id lives in the DB snapshot only
        Assert.True(scope.GetProperty("sentToRag").GetBoolean());
        Assert.Equal("rag", root.GetProperty("focus").GetProperty("origin").GetString());
        var outcome = root.GetProperty("outcomes")[0];
        Assert.Equal("rag", outcome.GetProperty("origin").GetString());
        Assert.Equal(indexIds[chat.Repos[0]], outcome.GetProperty("indexId").GetString());
        var citation = root.GetProperty("citations")[0];
        Assert.Equal(indexIds[chat.Repos[0]], citation.GetProperty("indexId").GetString());
        Assert.False(citation.TryGetProperty("snippet", out _)); // snippet/score stay in the citation snapshot

        // The message's own citation snapshot (what the browser sees) has no index id.
        Assert.DoesNotContain("indexId", assistant.Citations!, StringComparison.OrdinalIgnoreCase);
    }

    [Fact]
    public async Task Rag_Fields_Are_Used_As_Returned_Citation_Repository_And_Commit_Come_From_The_Citation()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        env.Rag.OnQueryMultiFor = (scope, _) => new RagMultiAnswer("completed", "answered", "see [1] and [2]",
            new RagMultiFocus([], [], [], false, null),
            [.. scope.Select(s => new RagRepositoryOutcome(s.RepositoryId, s.IndexId, "ignored-outcome-sha", "searched_with_evidence", null, 1, 5))],
            [
                new RagMultiCitation(1, scope[1].RepositoryId, scope[1].IndexId, "sha-of-second", "b.py", "f", "function", 3, 9, "code b", 0.5),
                new RagMultiCitation(2, scope[0].RepositoryId, scope[0].IndexId, null, "a.py", null, null, 1, 2, "code a", null),
            ], null, 7);

        var assistant = (await Json(await AskAsync(env, chat.ConversationId))).GetProperty("assistantMessage");

        var citations = assistant.GetProperty("citations").EnumerateArray().ToList();
        Assert.Equal(chat.Repos[1], citations[0].GetProperty("repositoryId").GetGuid());
        Assert.Equal("sha-of-second", citations[0].GetProperty("commitSha").GetString());
        Assert.Equal(chat.Repos[0], citations[1].GetProperty("repositoryId").GetGuid());
        Assert.Equal("ignored-outcome-sha", citations[1].GetProperty("commitSha").GetString()); // none on the citation: the outcome's
        Assert.Equal(7, assistant.GetProperty("latencyMs").GetInt32());
    }

    // =========================================================================================================
    // the fake RAG scenarios, end to end through the API
    // =========================================================================================================

    [Fact]
    public async Task Fake_Fallback_Marks_The_Searched_Non_Focused_Repository_As_Fallback()
    {
        var env = await NewEnvAsync(fake: true);
        var chat = await NewChatAsync(env, 2);

        var response = await AskAsync(env, chat.ConversationId, "fake:fallback please", focus: [chat.Repos[0]]);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var assistant = (await Json(response)).GetProperty("assistantMessage");
        Assert.Equal("completed", assistant.GetProperty("executionStatus").GetString());
        Assert.True(assistant.GetProperty("fallbackTriggered").GetBoolean());
        Assert.Equal("focused_evidence_insufficient", assistant.GetProperty("fallbackReason").GetString());
        var sources = assistant.GetProperty("sources").EnumerateArray().ToList();
        Assert.True(sources[0].GetProperty("focused").GetBoolean());
        Assert.False(sources[0].GetProperty("usedAsFallback").GetBoolean());
        Assert.False(sources[1].GetProperty("focused").GetBoolean());
        Assert.True(sources[1].GetProperty("usedAsFallback").GetBoolean());
        Assert.Equal(2, assistant.GetProperty("citations").GetArrayLength());
        Assert.Equal("rag", (await SnapshotInDb(env, chat.ConversationId)).Focus!.Origin);
    }

    [Fact]
    public async Task Fake_Fallback_Generation_Failed_Is_Forwarded_As_Partial_No_Evidence_With_The_V05_Reason()
    {
        var env = await NewEnvAsync(fake: true);
        var chat = await NewChatAsync(env, 2);

        var response = await AskAsync(env, chat.ConversationId, "fake:fallback_generation_failed please", focus: [chat.Repos[0]]);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var assistant = (await Json(response)).GetProperty("assistantMessage");
        Assert.Equal("partial", assistant.GetProperty("executionStatus").GetString());
        Assert.Equal("no_evidence", assistant.GetProperty("answerStatus").GetString());
        Assert.True(assistant.GetProperty("fallbackTriggered").GetBoolean());
        Assert.Equal("focused_generation_no_evidence", assistant.GetProperty("fallbackReason").GetString());
        Assert.Equal(0, assistant.GetProperty("citations").GetArrayLength());
        var sources = assistant.GetProperty("sources").EnumerateArray().ToList();
        Assert.True(sources[0].GetProperty("focused").GetBoolean());
        Assert.True(sources[1].GetProperty("usedAsFallback").GetBoolean());
        var snapshot = await SnapshotInDb(env, chat.ConversationId);
        Assert.Equal("focused_generation_no_evidence", snapshot.Focus!.FallbackReason);
    }

    [Fact]
    public async Task Fake_Partial_Reports_The_Failed_Source_And_Keeps_The_Answer()
    {
        var env = await NewEnvAsync(fake: true);
        var chat = await NewChatAsync(env, 2);

        var response = await AskAsync(env, chat.ConversationId, "fake:partial please");

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var assistant = (await Json(response)).GetProperty("assistantMessage");
        Assert.Equal("partial", assistant.GetProperty("executionStatus").GetString());
        Assert.Equal("answered", assistant.GetProperty("answerStatus").GetString());
        var failed = assistant.GetProperty("sources").EnumerateArray().Single(s => s.GetProperty("outcome").GetString() == "failed");
        Assert.Equal("timeout", failed.GetProperty("reason").GetString());
        Assert.NotEqual("", assistant.GetProperty("content").GetString());
    }

    [Fact]
    public async Task Fake_No_Evidence_Is_A_Normal_Answer_Without_Citations()
    {
        var env = await NewEnvAsync(fake: true);
        var chat = await NewChatAsync(env, 2);

        var response = await AskAsync(env, chat.ConversationId, "fake:no_evidence please");

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var assistant = (await Json(response)).GetProperty("assistantMessage");
        Assert.Equal("completed", assistant.GetProperty("executionStatus").GetString());
        Assert.Equal("no_evidence", assistant.GetProperty("answerStatus").GetString());
        Assert.Equal(0, assistant.GetProperty("citations").GetArrayLength());
        Assert.All(assistant.GetProperty("sources").EnumerateArray(), s => Assert.Equal("searched_no_evidence", s.GetProperty("outcome").GetString()));
    }

    [Fact]
    public async Task Fake_All_Unavailable_Is_503_With_The_Turn_And_Its_Sources_In_The_History()
    {
        var env = await NewEnvAsync(fake: true);
        var chat = await NewChatAsync(env, 2);
        var indexIds = await IndexIdsInDb(env);

        var response = await AskAsync(env, chat.ConversationId, "fake:unavailable please");

        Assert.Equal(HttpStatusCode.ServiceUnavailable, response.StatusCode);
        var raw = await response.Content.ReadAsStringAsync();
        var problem = JsonSerializer.Deserialize<Problem>(raw, Web)!;
        Assert.Equal("ALL_SOURCES_UNAVAILABLE", problem.Code);
        Assert.False(string.IsNullOrWhiteSpace(problem.Detail));
        AssertNoIndexLeak(raw, indexIds.Values);
        Assert.DoesNotContain("ALL_INDEXES_UNAVAILABLE", raw);
        Assert.DoesNotContain("repository_outcomes", raw);

        var history = await HistoryAsync(env, chat.ConversationId);
        Assert.Equal(["user", "assistant"], history.Select(m => m.GetProperty("role").GetString()));
        var assistant = history[1];
        Assert.Equal("ALL_SOURCES_UNAVAILABLE", assistant.GetProperty("errorCode").GetString());
        Assert.Equal(JsonValueKind.Null, assistant.GetProperty("executionStatus").ValueKind);
        Assert.Equal(["unavailable", "unavailable"], SourceNames(assistant));
        Assert.All(assistant.GetProperty("sources").EnumerateArray(), s => Assert.Equal("index_not_ready", s.GetProperty("reason").GetString()));
        Assert.Equal(2, assistant.GetProperty("scopeSnapshot").GetArrayLength());
        AssertNoIndexLeak(JsonSerializer.Serialize(history), indexIds.Values);
    }

    // =========================================================================================================
    // Focus rules (F11, Q01, F12)
    // =========================================================================================================

    [Fact]
    public async Task Focus_Outside_The_Scope_Of_Another_User_Or_Unknown_Gets_One_And_The_Same_400_Before_Any_RAG_Call()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        var inProjectNotInScope = await ImportAsync(env);
        var stranger = await AuthTestClient.NewUserAsync(env.App);
        var strangerProject = (await (await stranger.PostAsync("/api/projects", new { name = "x" })).Content.ReadFromJsonAsync<ProjectDetailDto>())!;
        var foreign = await ImportAsync(env, as_: stranger, projectId: strangerProject.Id);

        var problems = new List<Problem>();
        foreach (var focus in new[] { inProjectNotInScope, foreign, Guid.NewGuid(), Guid.Empty })
        {
            var response = await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0], focus]);
            Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
            problems.Add(await ProblemOf(response));
        }

        Assert.All(problems, p => Assert.Equal("FOCUS_NOT_IN_SCOPE", p.Code));
        Assert.Single(problems.Select(p => p.Detail).Distinct()); // nothing tells the cases apart
        Assert.Single(problems.Select(p => p.Title).Distinct());
        Assert.Empty(env.Rag.MultiQueries);
        Assert.Empty(await MessagesInDb(env, chat.ConversationId));
    }

    [Fact]
    public async Task Focus_Is_Judged_Against_The_Current_Scope_So_A_Removed_Repository_Is_Rejected()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        Assert.Equal(HttpStatusCode.NoContent, (await env.Client.DeleteAsync($"/api/conversations/{chat.ConversationId}/repositories/{chat.Repos[1]}")).StatusCode);

        var response = await AskAsync(env, chat.ConversationId, focus: [chat.Repos[1]]);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Equal("FOCUS_NOT_IN_SCOPE", (await ProblemOf(response)).Code);
        Assert.Empty(env.Rag.MultiQueries);
    }

    [Fact]
    public async Task Duplicate_Focus_Is_400_Invalid_Request_On_The_Focus_Field_And_Nothing_Is_Sent_Or_Stored()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);

        var response = await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0], chat.Repos[0]]);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        var problem = await ProblemOf(response);
        Assert.Equal("INVALID_REQUEST", problem.Code);
        Assert.True(problem.Errors!.ContainsKey("FocusRepositoryIds"));
        Assert.Empty(env.Rag.MultiQueries);
        Assert.Empty(await MessagesInDb(env, chat.ConversationId));
    }

    [Fact]
    public async Task More_Focus_Ids_Than_The_Scope_Cap_Is_400_Invalid_Request()
    {
        var env = await NewEnvAsync(false, ("CONVERSATION_SCOPE_MAX", "2"));
        var chat = await NewChatAsync(env, 2);

        var response = await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0], chat.Repos[1], Guid.NewGuid()]);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        var problem = await ProblemOf(response);
        Assert.Equal("INVALID_REQUEST", problem.Code);
        Assert.True(problem.Errors!.ContainsKey("FocusRepositoryIds"));
        Assert.Empty(env.Rag.MultiQueries);
    }

    [Fact]
    public async Task A_Plain_Validation_Error_Keeps_Its_Shape_Without_A_Code()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 1);

        var response = await AskAsync(env, chat.ConversationId, question: "");

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        var problem = await ProblemOf(response);
        Assert.Null(problem.Code);
        Assert.True(problem.Errors!.ContainsKey("Question"));
    }

    [Fact]
    public async Task Ownership_Is_Checked_After_The_Body_And_Before_Focus_Or_Scope()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 1);
        var stranger = await AuthTestClient.NewUserAsync(env.App);

        var notYours = await AskAsync(env, chat.ConversationId, focus: [Guid.NewGuid()], as_: stranger);
        var badBody = await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0], chat.Repos[0]], as_: stranger);
        var unknown = await AskAsync(env, Guid.NewGuid(), focus: [Guid.NewGuid()]);

        Assert.Equal(HttpStatusCode.NotFound, notYours.StatusCode);
        Assert.Equal(HttpStatusCode.BadRequest, badBody.StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, unknown.StatusCode);
        Assert.Equal((await ProblemOf(notYours)).Detail, (await ProblemOf(unknown)).Detail);
        Assert.Empty(env.Rag.MultiQueries);
    }

    [Fact]
    public async Task Index_Ids_And_Scope_In_The_Body_Are_Ignored_And_RAG_Gets_The_Index_Ids_From_The_Database()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        var indexIds = await IndexIdsInDb(env);

        var response = await env.Client.PostAsync($"/api/conversations/{chat.ConversationId}/messages", new Dictionary<string, object?>
        {
            ["question"] = "where?",
            ["indexId"] = "idx-forged",
            ["index_id"] = "idx-forged-2",
            ["IndexId"] = "idx-forged-3",
            ["scope"] = new[] { new { repositoryId = Guid.NewGuid(), indexId = "idx-forged-4" } },
            ["repositoryIds"] = new[] { Guid.NewGuid() },
        });

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var call = Assert.Single(env.Rag.MultiQueries);
        Assert.Equal(chat.Repos.Select(r => indexIds[r]), call.Scope.Select(s => s.IndexId));
        Assert.Equal(chat.Repos.Select(D), call.Scope.Select(s => s.RepositoryId));
        Assert.DoesNotContain(call.Scope, s => s.IndexId.StartsWith("idx-forged"));
    }

    // =========================================================================================================
    // Scope states
    // =========================================================================================================

    [Fact]
    public async Task An_Empty_Scope_Is_409_No_Repository_In_Scope_And_Nothing_Is_Stored()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 1);
        Assert.Equal(HttpStatusCode.NoContent, (await env.Client.DeleteAsync($"/api/repositories/{chat.Repos[0]}")).StatusCode); // cascades the membership

        var response = await AskAsync(env, chat.ConversationId);

        Assert.Equal(HttpStatusCode.Conflict, response.StatusCode);
        Assert.Equal("NO_REPOSITORY_IN_SCOPE", (await ProblemOf(response)).Code);
        Assert.Empty(env.Rag.MultiQueries);
        Assert.Empty(await MessagesInDb(env, chat.ConversationId));
    }

    [Fact]
    public async Task A_Legacy_Conversation_With_No_Scope_Is_409_Not_A_Crash()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 1);
        await InDb(env.App, db => db.ConversationRepositories.Where(x => x.ConversationId == chat.ConversationId).ExecuteDeleteAsync());

        var response = await AskAsync(env, chat.ConversationId, focus: []);

        Assert.Equal(HttpStatusCode.Conflict, response.StatusCode);
        Assert.Equal("NO_REPOSITORY_IN_SCOPE", (await ProblemOf(response)).Code);
    }

    [Fact]
    public async Task Focus_On_An_Empty_Scope_Is_Reported_As_Outside_The_Scope()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 1);
        await InDb(env.App, db => db.ConversationRepositories.Where(x => x.ConversationId == chat.ConversationId).ExecuteDeleteAsync());

        var response = await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0]]);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Equal("FOCUS_NOT_IN_SCOPE", (await ProblemOf(response)).Code);
    }

    [Fact]
    public async Task When_No_Repository_Is_Ready_The_Turn_Is_Stored_With_Web_Outcomes_Then_409()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        await SetStatusAsync(env, chat.Repos[0], IndexStatus.Embedding);
        await SetStatusAsync(env, chat.Repos[1], IndexStatus.Failed);

        var response = await AskAsync(env, chat.ConversationId, "anything?", focus: [chat.Repos[0]]);

        Assert.Equal(HttpStatusCode.Conflict, response.StatusCode);
        Assert.Equal("NO_REPOSITORY_IN_SCOPE", (await ProblemOf(response)).Code);
        Assert.Empty(env.Rag.MultiQueries);

        var history = await HistoryAsync(env, chat.ConversationId);
        Assert.Equal(["user", "assistant"], history.Select(m => m.GetProperty("role").GetString()));
        Assert.Equal([chat.Repos[0]], history[0].GetProperty("focusRepositoryIds").EnumerateArray().Select(e => e.GetGuid()));
        var assistant = history[1];
        Assert.Equal("NO_REPOSITORY_IN_SCOPE", assistant.GetProperty("errorCode").GetString());
        Assert.Equal("", assistant.GetProperty("content").GetString());
        Assert.Equal(["unavailable", "unavailable"], SourceNames(assistant));
        Assert.All(assistant.GetProperty("sources").EnumerateArray(), s =>
        {
            Assert.Equal("repository_not_ready", s.GetProperty("reason").GetString());
            Assert.Equal(0, s.GetProperty("evidenceCount").GetInt32());
        });

        var stored = await SnapshotInDb(env, chat.ConversationId);
        Assert.Equal("NO_REPOSITORY_IN_SCOPE", stored.ErrorCode);
        Assert.All(stored.Scope, s => Assert.False(s.SentToRag));
        Assert.All(stored.Outcomes, o => Assert.Equal(SnapshotOrigin.Web, o.Origin));
        Assert.Null(stored.Focus);
    }

    [Fact]
    public async Task A_Member_That_Is_Not_Ready_Is_Left_Out_Of_The_Request_And_Reported_As_Unavailable()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 3);
        await SetStatusAsync(env, chat.Repos[1], IndexStatus.Embedding);

        var response = await AskAsync(env, chat.ConversationId);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var call = Assert.Single(env.Rag.MultiQueries);
        Assert.Equal([D(chat.Repos[0]), D(chat.Repos[2])], call.Scope.Select(s => s.RepositoryId));

        var assistant = (await Json(response)).GetProperty("assistantMessage");
        Assert.Equal(3, assistant.GetProperty("scopeSnapshot").GetArrayLength()); // the Scope as it was, not-ready member included
        var sources = assistant.GetProperty("sources").EnumerateArray().ToList();
        Assert.Equal("searched_with_evidence", sources[0].GetProperty("outcome").GetString());
        Assert.Equal("unavailable", sources[1].GetProperty("outcome").GetString());
        Assert.Equal("repository_not_ready", sources[1].GetProperty("reason").GetString());
        Assert.Equal(0, sources[1].GetProperty("evidenceCount").GetInt32());
        Assert.Equal(JsonValueKind.Null, sources[1].GetProperty("latencyMs").ValueKind);

        var stored = await SnapshotInDb(env, chat.ConversationId);
        Assert.Equal([true, false, true], stored.Scope.Select(s => s.SentToRag));
        Assert.Equal([SnapshotOrigin.Rag, SnapshotOrigin.Web, SnapshotOrigin.Rag], stored.Outcomes.Select(o => o.Origin));
    }

    [Fact]
    public async Task Focus_Made_Only_Of_Unavailable_Repositories_Is_Dropped_And_Recorded_As_A_Web_Fallback()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        await SetStatusAsync(env, chat.Repos[0], IndexStatus.Embedding);

        var response = await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0]]);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        Assert.Null(Assert.Single(env.Rag.MultiQueries).Focus); // RAG gets no Focus
        var body = await Json(response);
        Assert.Equal([chat.Repos[0]], body.GetProperty("userMessage").GetProperty("focusRepositoryIds").EnumerateArray().Select(e => e.GetGuid())); // as submitted
        var assistant = body.GetProperty("assistantMessage");
        Assert.True(assistant.GetProperty("fallbackTriggered").GetBoolean());
        Assert.Equal("focused_sources_unavailable", assistant.GetProperty("fallbackReason").GetString());
        var sources = assistant.GetProperty("sources").EnumerateArray().ToList();
        Assert.True(sources[0].GetProperty("focused").GetBoolean());
        Assert.False(sources[0].GetProperty("usedAsFallback").GetBoolean());
        Assert.True(sources[1].GetProperty("usedAsFallback").GetBoolean()); // what RAG searched instead

        var stored = await SnapshotInDb(env, chat.ConversationId);
        Assert.Equal(SnapshotOrigin.Web, stored.Focus!.Origin);
        Assert.Equal([chat.Repos[0]], stored.FocusRequested);
        Assert.Empty(stored.FocusSent);
        Assert.Empty(stored.Focus.SearchedFocusRepositoryIds);
        Assert.Equal([chat.Repos[1]], stored.Focus.FallbackRepositoryIds);
    }

    [Fact]
    public async Task Focus_That_Is_Only_Partly_Unavailable_Sends_The_Part_That_Can_Be_Searched()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 3);
        await SetStatusAsync(env, chat.Repos[0], IndexStatus.Embedding);

        await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0], chat.Repos[2]]);

        Assert.Equal([D(chat.Repos[2])], Assert.Single(env.Rag.MultiQueries).Focus);
        var stored = await SnapshotInDb(env, chat.ConversationId);
        Assert.Equal([chat.Repos[0], chat.Repos[2]], stored.FocusRequested);
        Assert.Equal([chat.Repos[2]], stored.FocusSent);
        Assert.Equal(SnapshotOrigin.Rag, stored.Focus!.Origin); // RAG's own focus handling applies: the Web did not intervene
        Assert.False(stored.Focus.FallbackTriggered);
    }

    [Fact]
    public async Task A_Repository_That_Lost_Its_Index_Is_Not_Sent()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        await InDb(env.App, db => db.Repositories.Where(r => r.Id == chat.Repos[1]).ExecuteUpdateAsync(u => u.SetProperty(r => r.IndexId, (string?)null)));

        var response = await AskAsync(env, chat.ConversationId);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        Assert.Equal([D(chat.Repos[0])], Assert.Single(env.Rag.MultiQueries).Scope.Select(s => s.RepositoryId));
    }

    // =========================================================================================================
    // failures: stored with their snapshot, then the same status codes as before
    // =========================================================================================================

    [Theory]
    [InlineData(RagFailureKind.Timeout, "TIMEOUT", HttpStatusCode.GatewayTimeout, "TIMEOUT")]
    [InlineData(RagFailureKind.LlmError, "LLM_ERROR", HttpStatusCode.BadGateway, "LLM_ERROR")]
    [InlineData(RagFailureKind.Unavailable, "RAG_UNAVAILABLE", HttpStatusCode.BadGateway, "RAG_UNAVAILABLE")]
    [InlineData(RagFailureKind.Internal, "INTERNAL_ERROR", HttpStatusCode.BadGateway, "RAG_UNAVAILABLE")]
    [InlineData(RagFailureKind.InvalidResponse, "RAG_INVALID_RESPONSE", HttpStatusCode.BadGateway, "RAG_UNAVAILABLE")]
    public async Task A_Failed_Rag_Call_Stores_The_Turn_With_An_Error_Snapshot_And_Returns_The_Usual_Status(
        RagFailureKind kind, string ragCode, HttpStatusCode status, string browserCode)
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        env.Rag.QueryMultiError = RecordingRagClient.Error(kind, ragCode);

        var response = await AskAsync(env, chat.ConversationId, "will fail", focus: [chat.Repos[1]]);

        Assert.Equal(status, response.StatusCode);
        Assert.Equal(browserCode, (await ProblemOf(response)).Code);
        Assert.Single(env.Rag.MultiQueries); // never retried

        var history = await HistoryAsync(env, chat.ConversationId);
        Assert.Equal(["user", "assistant"], history.Select(m => m.GetProperty("role").GetString()));
        Assert.Equal("will fail", history[0].GetProperty("content").GetString());
        Assert.Equal([chat.Repos[1]], history[0].GetProperty("focusRepositoryIds").EnumerateArray().Select(e => e.GetGuid()));
        var assistant = history[1];
        Assert.Equal(ragCode, assistant.GetProperty("errorCode").GetString());
        Assert.Equal("", assistant.GetProperty("content").GetString());
        Assert.Equal(JsonValueKind.Null, assistant.GetProperty("executionStatus").ValueKind);
        Assert.Equal(JsonValueKind.Null, assistant.GetProperty("fallbackTriggered").ValueKind);
        Assert.Equal(2, assistant.GetProperty("scopeSnapshot").GetArrayLength());
        Assert.Equal(["unknown", "unknown"], SourceNames(assistant));
        Assert.All(assistant.GetProperty("sources").EnumerateArray(), s =>
        {
            Assert.Equal("request_failed", s.GetProperty("reason").GetString());
            Assert.Equal(JsonValueKind.Null, s.GetProperty("evidenceCount").ValueKind);
        });

        var stored = await SnapshotInDb(env, chat.ConversationId);
        Assert.Equal(ragCode, stored.ErrorCode);
        Assert.Null(stored.Focus);
        Assert.All(stored.Outcomes, o => Assert.Equal(SnapshotOrigin.Web, o.Origin));
    }

    [Theory]
    [InlineData(RagFailureKind.Unauthorized, "UNAUTHORIZED", HttpStatusCode.BadGateway)]
    [InlineData(RagFailureKind.Invalid, "INVALID_REQUEST", HttpStatusCode.UnprocessableEntity)]
    public async Task A_Rejected_Key_Or_Request_Is_A_Bug_Or_Configuration_Problem_And_Is_Not_Stored(RagFailureKind kind, string code, HttpStatusCode status)
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 1);
        env.Rag.QueryMultiError = RecordingRagClient.Error(kind, code);

        var response = await AskAsync(env, chat.ConversationId);

        Assert.Equal(status, response.StatusCode);
        Assert.Empty(await MessagesInDb(env, chat.ConversationId));
    }

    [Fact]
    public async Task All_Indexes_Unavailable_Uses_The_Outcomes_Rag_Reported_And_Fills_The_Gaps_From_The_Scope()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 3);
        var indexIds = await IndexIdsInDb(env);
        // Sparse, like the yaml example: no index_id, no commit_sha, no evidence count, and the third repository is missing.
        env.Rag.QueryMultiError = new RagAllIndexesUnavailableException([
            new RagRepositoryOutcome(D(chat.Repos[0]), null, null, "unavailable", "index_not_ready", 0, null),
            new RagRepositoryOutcome(D(chat.Repos[1]), null, null, "unavailable", "storage_error", 0, null),
            new RagRepositoryOutcome(D(Guid.NewGuid()), "idx-other", null, "unavailable", "index_not_ready", 0, null), // not ours: ignored
        ]);

        var response = await AskAsync(env, chat.ConversationId);

        Assert.Equal(HttpStatusCode.ServiceUnavailable, response.StatusCode);
        Assert.Equal("ALL_SOURCES_UNAVAILABLE", (await ProblemOf(response)).Code);
        var stored = await SnapshotInDb(env, chat.ConversationId);
        Assert.Equal("ALL_SOURCES_UNAVAILABLE", stored.ErrorCode);
        Assert.Equal(3, stored.Outcomes.Count);
        Assert.Equal(["index_not_ready", "storage_error", "request_failed"], stored.Outcomes.Select(o => o.Reason));
        Assert.Equal([SnapshotOrigin.Rag, SnapshotOrigin.Rag, SnapshotOrigin.Web], stored.Outcomes.Select(o => o.Origin));
        Assert.Equal(chat.Repos.Select(r => indexIds[r]), stored.Outcomes.Select(o => o.IndexId)); // filled from the DB
    }

    [Fact]
    public async Task A_Response_Naming_A_Repository_Outside_The_Request_Is_Refused_And_Recorded_As_A_Failed_Call()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        var outsider = D(Guid.NewGuid());
        env.Rag.OnQueryMultiFor = (scope, _) => new RagMultiAnswer("completed", "answered", "LEAKED-ANSWER [1]",
            new RagMultiFocus([], [], [], false, null),
            [.. scope.Select(s => new RagRepositoryOutcome(s.RepositoryId, s.IndexId, "c", "searched_with_evidence", null, 1, 1))],
            [new RagMultiCitation(1, outsider, "idx-outsider", "c", "secret.py", null, null, 1, 2, "LEAKED-SNIPPET", 0.9)], null, 1);

        var response = await AskAsync(env, chat.ConversationId);

        Assert.Equal(HttpStatusCode.BadGateway, response.StatusCode);
        Assert.Equal("RAG_UNAVAILABLE", (await ProblemOf(response)).Code);
        var stored = (await MessagesInDb(env, chat.ConversationId)).Last();
        Assert.Equal("RAG_INVALID_RESPONSE", stored.ErrorCode);
        Assert.DoesNotContain("LEAKED", stored.Content + stored.Citations + stored.RetrievalSnapshot);
    }

    [Fact]
    public async Task An_Outcome_That_Rag_Does_Not_Report_Is_Recorded_As_Unknown()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        env.Rag.OnQueryMultiFor = (scope, _) => new RagMultiAnswer("completed", "answered", "a",
            new RagMultiFocus([], [], [], false, null),
            [new RagRepositoryOutcome(scope[0].RepositoryId, scope[0].IndexId, "c", "searched_with_evidence", null, 1, 1)],
            [], null, 1);

        var assistant = (await Json(await AskAsync(env, chat.ConversationId))).GetProperty("assistantMessage");

        var second = assistant.GetProperty("sources")[1];
        Assert.Equal("unknown", second.GetProperty("outcome").GetString());
        Assert.Equal("outcome_missing", second.GetProperty("reason").GetString());
    }

    // =========================================================================================================
    // a lost index marks the repository Failed, as the single flow does
    // =========================================================================================================

    [Fact]
    public async Task Outcome_Index_Not_Found_Marks_That_Repository_Failed_And_The_Next_Question_Skips_It()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        env.Rag.OnQueryMultiFor = (scope, _) => new RagMultiAnswer("partial", "answered", "a [1]",
            new RagMultiFocus([], [], [], false, null),
            [
                new RagRepositoryOutcome(scope[0].RepositoryId, scope[0].IndexId, "c", "searched_with_evidence", null, 1, 1),
                new RagRepositoryOutcome(scope[1].RepositoryId, scope[1].IndexId, null, "unavailable", "index_not_found", 0, null),
            ],
            [new RagMultiCitation(1, scope[0].RepositoryId, scope[0].IndexId, "c", "a.py", null, null, 1, 2, "x", 0.5)], null, 1);

        var first = await AskAsync(env, chat.ConversationId);
        Assert.Equal(HttpStatusCode.Created, first.StatusCode);

        var repo = (await (await env.Client.GetAsync($"/api/repositories/{chat.Repos[1]}")).Content.ReadFromJsonAsync<RepositoryDto>())!;
        Assert.Equal("failed", repo.Status);
        Assert.Equal("INDEX_NOT_FOUND", repo.ErrorCode);
        Assert.Equal("ready", (await (await env.Client.GetAsync($"/api/repositories/{chat.Repos[0]}")).Content.ReadFromJsonAsync<RepositoryDto>())!.Status);

        // The first answer keeps what RAG said; the second question does not send the failed repository.
        var firstSources = (await Json(first)).GetProperty("assistantMessage").GetProperty("sources");
        Assert.Equal("index_not_found", firstSources[1].GetProperty("reason").GetString());
        env.Rag.OnQueryMultiFor = null;
        await AskAsync(env, chat.ConversationId);
        Assert.Equal([D(chat.Repos[0])], env.Rag.MultiQueries[1].Scope.Select(s => s.RepositoryId));
    }

    [Fact]
    public async Task Index_Not_Found_In_A_503_Also_Marks_The_Repository_Failed()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 1);
        env.Rag.QueryMultiError = new RagAllIndexesUnavailableException([
            new RagRepositoryOutcome(D(chat.Repos[0]), null, null, "unavailable", "index_not_found", 0, null)]);

        var response = await AskAsync(env, chat.ConversationId);

        Assert.Equal(HttpStatusCode.ServiceUnavailable, response.StatusCode);
        var repo = (await (await env.Client.GetAsync($"/api/repositories/{chat.Repos[0]}")).Content.ReadFromJsonAsync<RepositoryDto>())!;
        Assert.Equal("failed", repo.Status);
        Assert.Equal("INDEX_NOT_FOUND", repo.ErrorCode);
        Assert.Equal("index_not_found", (await SnapshotInDb(env, chat.ConversationId)).Outcomes[0].Reason); // history keeps RAG's word
    }

    [Fact]
    public async Task A_Repository_Deleted_While_RAG_Was_Answering_Does_Not_Break_The_Turn()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        var gone = chat.Repos[1];
        env.Rag.OnQueryMultiFor = (scope, _) =>
        {
            // The user deletes the repository while the RAG call is in flight; RAG still reports its index as lost.
            Assert.Equal(HttpStatusCode.NoContent, env.Client.DeleteAsync($"/api/repositories/{gone}").GetAwaiter().GetResult().StatusCode);
            return new RagMultiAnswer("partial", "answered", "a [1]", new RagMultiFocus([], [], [], false, null),
                [
                    new RagRepositoryOutcome(scope[0].RepositoryId, scope[0].IndexId, "c", "searched_with_evidence", null, 1, 1),
                    new RagRepositoryOutcome(scope[1].RepositoryId, scope[1].IndexId, null, "unavailable", "index_not_found", 0, null),
                ],
                [new RagMultiCitation(1, scope[1].RepositoryId, scope[1].IndexId, "c", "b.py", null, null, 1, 2, "kept snippet", 0.5)], null, 1);
        };

        var response = await AskAsync(env, chat.ConversationId);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var history = await HistoryAsync(env, chat.ConversationId);
        Assert.Equal(2, history.Count);
        var assistant = history[1];
        Assert.Equal(2, assistant.GetProperty("scopeSnapshot").GetArrayLength()); // still lists the repository that is gone now
        Assert.Equal(gone, assistant.GetProperty("citations")[0].GetProperty("repositoryId").GetGuid());
        Assert.Equal("kept snippet", assistant.GetProperty("citations")[0].GetProperty("snippet").GetString());
    }

    // =========================================================================================================
    // history is immutable (H2, D14)
    // =========================================================================================================

    [Fact]
    public async Task Changing_The_Scope_Or_Deleting_A_Repository_Does_Not_Change_A_Stored_Turn()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 3);
        Assert.Equal(HttpStatusCode.Created, (await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0]])).StatusCode);
        var before = (await HistoryAsync(env, chat.ConversationId)).Select(m => m.GetRawText()).ToList();
        var snapshotBefore = (await MessagesInDb(env, chat.ConversationId)).Last().RetrievalSnapshot;

        // Remove one repository from the Scope, delete another, then add a new one.
        Assert.Equal(HttpStatusCode.NoContent, (await env.Client.DeleteAsync($"/api/conversations/{chat.ConversationId}/repositories/{chat.Repos[1]}")).StatusCode);
        Assert.Equal(HttpStatusCode.NoContent, (await env.Client.DeleteAsync($"/api/repositories/{chat.Repos[0]}")).StatusCode);
        var added = await ImportAsync(env);
        Assert.Equal(HttpStatusCode.OK, (await env.Client.PostAsync($"/api/conversations/{chat.ConversationId}/repositories", new { repositoryId = added })).StatusCode);

        var after = (await HistoryAsync(env, chat.ConversationId)).Select(m => m.GetRawText()).ToList();
        Assert.Equal(before, after);
        Assert.Equal(snapshotBefore, (await MessagesInDb(env, chat.ConversationId)).Last().RetrievalSnapshot);

        // And the current Scope is judged on its own: the deleted repository is no longer a valid Focus.
        var again = await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0]]);
        Assert.Equal("FOCUS_NOT_IN_SCOPE", (await ProblemOf(again)).Code);
    }

    [Fact]
    public async Task A_Later_Question_Writes_A_New_Snapshot_And_Leaves_The_Earlier_One_Alone()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        await AskAsync(env, chat.ConversationId, "first");
        var firstSnapshot = (await MessagesInDb(env, chat.ConversationId)).Last().RetrievalSnapshot;
        await SetStatusAsync(env, chat.Repos[1], IndexStatus.Embedding);

        await AskAsync(env, chat.ConversationId, "second", focus: [chat.Repos[0]]);

        var assistants = (await MessagesInDb(env, chat.ConversationId)).Where(m => m.Role == MessageRole.Assistant).ToList();
        Assert.Equal(2, assistants.Count);
        Assert.Equal(firstSnapshot, assistants[0].RetrievalSnapshot);
        Assert.NotEqual(assistants[0].RetrievalSnapshot, assistants[1].RetrievalSnapshot);
    }

    [Fact]
    public async Task Single_And_Multi_Messages_Can_Share_A_History()
    {
        // A conversation asked in single mode, then the flag flips to multi: old messages read with null D40 fields.
        var rag = new RecordingRagClient();
        using var single = factory.With(rag);
        var s = await NewUserWithConversationAsync(single, rag);
        Assert.Equal(HttpStatusCode.Created, (await s.Client.PostAsync($"/api/conversations/{s.ConversationId}/messages", new { question = "old" })).StatusCode);
        var oldMessages = await (await s.Client.GetAsync($"/api/conversations/{s.ConversationId}/messages")).Content.ReadFromJsonAsync<List<JsonElement>>();

        Assert.All(oldMessages!, m =>
        {
            Assert.Equal(JsonValueKind.Null, m.GetProperty("sources").ValueKind);
            Assert.Equal(JsonValueKind.Null, m.GetProperty("focusRepositoryIds").ValueKind);
        });
    }

    // =========================================================================================================
    // no index id anywhere, no user content in logs, rate limit
    // =========================================================================================================

    private static void AssertNoIndexLeak(string text, IEnumerable<string?> realIndexIds)
    {
        Assert.DoesNotContain("indexId", text, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("index_id", text, StringComparison.OrdinalIgnoreCase);
        foreach (var id in realIndexIds.Where(i => !string.IsNullOrEmpty(i)))
            Assert.DoesNotContain(id!, text);
    }

    [Fact]
    public async Task No_Response_Error_Or_History_Contains_An_Index_Id()
    {
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        var indexIds = (await IndexIdsInDb(env)).Values;
        var bodies = new List<string>();
        async Task Capture(HttpResponseMessage r) => bodies.Add(await r.Content.ReadAsStringAsync());

        await Capture(await AskAsync(env, chat.ConversationId));                                              // 201
        await Capture(await AskAsync(env, chat.ConversationId, focus: [Guid.NewGuid()]));                       // 400 FOCUS_NOT_IN_SCOPE
        await Capture(await AskAsync(env, chat.ConversationId, focus: [chat.Repos[0], chat.Repos[0]]));        // 400 INVALID_REQUEST
        env.Rag.QueryMultiError = new RagAllIndexesUnavailableException([new RagRepositoryOutcome(D(chat.Repos[0]), indexIds.First(), "c", "unavailable", "index_not_ready", 0, 1)]);
        await Capture(await AskAsync(env, chat.ConversationId));                                              // 503
        env.Rag.QueryMultiError = RecordingRagClient.Error(RagFailureKind.Timeout, "TIMEOUT");
        await Capture(await AskAsync(env, chat.ConversationId));                                              // 504
        env.Rag.QueryMultiError = null;
        await SetStatusAsync(env, chat.Repos[0], IndexStatus.Embedding);
        await SetStatusAsync(env, chat.Repos[1], IndexStatus.Embedding);
        await Capture(await AskAsync(env, chat.ConversationId));                                              // 409 all not ready
        await Capture(await env.Client.GetAsync($"/api/conversations/{chat.ConversationId}/messages"));       // history, all of the above
        await Capture(await env.Client.GetAsync($"/api/conversations/{chat.ConversationId}/repositories"));

        Assert.Equal(8, bodies.Count);
        Assert.All(bodies, body => AssertNoIndexLeak(body, indexIds));
    }

    [Fact]
    public async Task Question_And_Answer_Text_Are_Never_Logged_Nor_Are_Index_Ids()
    {
        var tag = Guid.NewGuid().ToString("N");
        var question = $"secret-question-{tag}";
        var answer = $"secret-answer-{tag}";
        var snippet = $"secret-snippet-{tag}";
        var env = await NewEnvAsync();
        var chat = await NewChatAsync(env, 2);
        var indexIds = (await IndexIdsInDb(env)).Values.ToList();
        env.Rag.OnQueryMultiFor = (scope, _) => new RagMultiAnswer("completed", "answered", answer,
            new RagMultiFocus([], [], [], false, null),
            [.. scope.Select(s => new RagRepositoryOutcome(s.RepositoryId, s.IndexId, "c", "searched_with_evidence", null, 1, 1))],
            [new RagMultiCitation(1, scope[0].RepositoryId, scope[0].IndexId, "c", "a.py", null, null, 1, 2, snippet, 0.5)], null, 1);

        Assert.Equal(HttpStatusCode.Created, (await AskAsync(env, chat.ConversationId, question)).StatusCode);
        env.Rag.OnQueryMultiFor = null;
        env.Rag.QueryMultiError = RecordingRagClient.Error(RagFailureKind.LlmError, "LLM_ERROR");
        Assert.Equal(HttpStatusCode.BadGateway, (await AskAsync(env, chat.ConversationId, question)).StatusCode);
        env.Rag.QueryMultiError = new RagAllIndexesUnavailableException([]);
        Assert.Equal(HttpStatusCode.ServiceUnavailable, (await AskAsync(env, chat.ConversationId, question)).StatusCode);

        var logs = factory.Logs.Entries.ToList();
        Assert.Contains(logs, l => l.Contains("Answered conversation") && l.Contains(chat.ConversationId.ToString())); // the anchor: it did log
        Assert.DoesNotContain(logs, l => l.Contains(tag));
        foreach (var id in indexIds) Assert.DoesNotContain(logs, l => l.Contains(id!));
    }

    [Fact]
    public async Task The_Ask_Rate_Limit_Applies_To_Multi_Too_And_A_Blocked_Request_Never_Reaches_RAG()
    {
        var env = await NewEnvAsync(false, ("RATE_LIMIT_ASK_PER_MINUTE", "2"));
        var chat = await NewChatAsync(env, 2);

        Assert.Equal(HttpStatusCode.Created, (await AskAsync(env, chat.ConversationId, "one")).StatusCode);
        Assert.Equal(HttpStatusCode.Created, (await AskAsync(env, chat.ConversationId, "two")).StatusCode);
        var blocked = await AskAsync(env, chat.ConversationId, "three");

        Assert.Equal(HttpStatusCode.TooManyRequests, blocked.StatusCode);
        Assert.Equal(2, env.Rag.MultiQueries.Count);
    }

    [Fact]
    public async Task The_First_Question_Becomes_The_Title_Like_In_Single_Mode()
    {
        var env = await NewEnvAsync();
        var repo = await ImportAsync(env);
        var created = await env.Client.PostAsync($"/api/projects/{env.ProjectId}/conversations", new { initialRepositoryId = repo });
        var id = (await created.Content.ReadFromJsonAsync<ConversationDto>())!.Id;

        await AskAsync(env, id, "How does login work?");

        var list = (await (await env.Client.GetAsync($"/api/projects/{env.ProjectId}/conversations")).Content.ReadFromJsonAsync<List<ConversationSummaryDto>>())!;
        Assert.Equal("How does login work?", Assert.Single(list).Title);
    }
}
