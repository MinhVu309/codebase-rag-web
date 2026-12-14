using Application.Rag;
using Domain.Enums;
using Infrastructure.Rag;

namespace Api.Tests.Rag;

public class FakeRagClientTests
{
    private readonly FakeRagClient _fake = new();

    private async Task<RagIndexStatus> IndexToReadyAsync(string repoUrl = "https://github.com/o/r")
    {
        var created = await _fake.CreateIndexAsync(repoUrl, "main", "c");
        RagIndexStatus status;
        do { status = await _fake.GetIndexAsync(created.IndexId); } while (status.Status != IndexStatus.Ready);
        return status;
    }

    private async Task<string> CreateReadyIndexAsync() => (await IndexToReadyAsync()).IndexId;

    [Fact]
    public async Task Ready_Carries_Language_Stats_That_Add_Up()
    {
        var status = await IndexToReadyAsync();

        Assert.Equal((12, 48, 0), (status.Files, status.Chunks, status.ParseFailures));
        Assert.Equal(12, status.FilesByLanguage!.Values.Sum());
        Assert.Equal(12, status.ChunkedFilesByLanguage!.Values.Sum());
        Assert.Equal(48, status.ChunksByLanguage!.Values.Sum());
        Assert.Empty(status.FailedByLanguage!);
        Assert.Empty(status.FailureSamples!);
        Assert.Equal(RagLanguages.All.Order(), status.FilesByLanguage.Keys.Order());
    }

    [Fact]
    public async Task A_Repo_Url_Containing_Partial_Ends_Ready_With_Parse_Failures()
    {
        var status = await IndexToReadyAsync("https://github.com/o/Partial-demo");

        Assert.Equal((12, 40, 2), (status.Files, status.Chunks, status.ParseFailures));
        Assert.Equal(2, status.FailedByLanguage!.Values.Sum());
        Assert.Equal(10, status.ChunkedFilesByLanguage!.Values.Sum());
        Assert.Equal(40, status.ChunksByLanguage!.Values.Sum());
        Assert.Equal(
            [new RagIndexFileFailure("src/broken.py", "python", "PARSER_ERROR"), new RagIndexFileFailure("src/Broken.cs", "c_sharp", "PARSER_ERROR")],
            status.FailureSamples);
    }

    [Theory]
    [InlineData("src/Program.cs", "c_sharp")]
    [InlineData("src/app.py", "python")]
    [InlineData("src/index.js", "javascript")]
    [InlineData("src/service.ts", "typescript")]
    [InlineData("src/App.tsx", "tsx")]
    [InlineData("src/Main.java", "java")]
    public async Task Each_Sample_File_Is_Served_With_Its_Contract_Language(string path, string language)
    {
        var file = await _fake.GetFileAsync(await CreateReadyIndexAsync(), path, 1, 100);

        Assert.Equal(language, file.Language);
        Assert.NotEmpty(file.Content);
    }

    [Theory]
    [InlineData("a.pyw", "python")]
    [InlineData("a.jsx", "javascript")]
    [InlineData("a.mjs", "javascript")]
    [InlineData("a.cjs", "javascript")]
    [InlineData("a.mts", "typescript")]
    [InlineData("a.cts", "typescript")]
    [InlineData("A.CS", "c_sharp")]
    [InlineData("a.md", null)]
    [InlineData("Makefile", null)]
    public void Extensions_Map_To_Contract_Languages(string path, string? language) =>
        Assert.Equal(language, FakeRagClient.LanguageFor(path));

    [Fact]
    public async Task Index_Progresses_To_Ready_Then_Answers_Queries_With_Citations()
    {
        var created = await _fake.CreateIndexAsync("https://github.com/o/r", "main", "c");
        Assert.Equal(IndexStatus.Pending, created.Status);

        var seen = new List<IndexStatus>();
        RagIndexStatus status;
        do { status = await _fake.GetIndexAsync(created.IndexId); seen.Add(status.Status); }
        while (status.Status != IndexStatus.Ready);

        Assert.Equal([IndexStatus.Cloning, IndexStatus.Parsing, IndexStatus.Embedding, IndexStatus.Ready], seen);
        Assert.NotNull(status.CommitSha);

        var answer = await _fake.QueryAsync(created.IndexId, "anything", 5);
        Assert.Contains("[1]", answer.Answer);
        Assert.Equal(1, Assert.Single(answer.Citations).RefId);
    }

    [Fact]
    public async Task Query_Before_Ready_Is_409_NotReady()
    {
        var created = await _fake.CreateIndexAsync("https://github.com/o/r", "main", "c");

        var ex = await Assert.ThrowsAsync<RagException>(() => _fake.QueryAsync(created.IndexId, "q", 5));

        Assert.Equal(RagFailureKind.NotReady, ex.Kind);
    }

    [Fact]
    public async Task Unknown_Index_Is_NotFound()
    {
        var ex = await Assert.ThrowsAsync<RagException>(() => _fake.GetIndexAsync("nope"));
        Assert.Equal(RagErrorCodes.IndexNotFound, ex.Code);
    }

    [Fact]
    public async Task Too_Large_Repo_Ends_Failed_With_Error_Code()
    {
        var created = await _fake.CreateIndexAsync("https://github.com/o/too-large", "main", "c");
        await _fake.GetIndexAsync(created.IndexId);

        var status = await _fake.GetIndexAsync(created.IndexId);

        Assert.Equal(IndexStatus.Failed, status.Status);
        Assert.Equal(RagErrorCodes.RepoTooLarge, status.Error!.Code);
    }

    [Fact]
    public async Task Invalid_Repo_Is_Rejected_Synchronously()
    {
        var ex = await Assert.ThrowsAsync<RagException>(() => _fake.CreateIndexAsync("https://github.com/o/invalid", "main", "c"));
        Assert.Equal(RagFailureKind.Invalid, ex.Kind);
    }

    [Fact]
    public async Task Files_Validates_Range_And_Path()
    {
        var id = await CreateReadyIndexAsync();

        var file = await _fake.GetFileAsync(id, "src/Program.cs", 1, 2);
        Assert.Equal(2, file.Content.Split('\n').Length);

        Assert.Equal(RagErrorCodes.InvalidRange,
            (await Assert.ThrowsAsync<RagException>(() => _fake.GetFileAsync(id, "src/Program.cs", 5, 2))).Code);
        Assert.Equal(RagErrorCodes.InvalidRange,
            (await Assert.ThrowsAsync<RagException>(() => _fake.GetFileAsync(id, "src/Program.cs", 1, 2001))).Code);
        Assert.Equal(RagErrorCodes.FileNotFound,
            (await Assert.ThrowsAsync<RagException>(() => _fake.GetFileAsync(id, "missing.cs", 1, 2))).Code);
    }

    [Fact]
    public async Task Delete_Is_Idempotent()
    {
        var id = await CreateReadyIndexAsync();

        await _fake.DeleteIndexAsync(id);
        await _fake.DeleteIndexAsync(id);

        await Assert.ThrowsAsync<RagException>(() => _fake.GetIndexAsync(id));
    }
}
