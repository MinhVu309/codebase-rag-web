using System.Net;
using System.Text.Json;
using Infrastructure.Options;
using static Api.Tests.Security.SecurityTestSupport;

namespace Api.Tests;

[Collection(ApiCollection.Name)]
public class ConfigEndpointTests(ApiFactory factory)
{
    [Fact]
    public async Task Config_Requires_Sign_In()
    {
        var response = await new AuthTestClient(factory).GetAsync("/api/config");

        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    [Fact]
    public async Task Default_Config_Is_Single_Repository_With_Exactly_The_Three_Public_Fields()
    {
        var client = await AuthTestClient.NewUserAsync(factory);

        var response = await client.GetAsync("/api/config");
        var body = await response.Content.ReadAsStringAsync();

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        using var json = JsonDocument.Parse(body);
        Assert.Equal(["multiRepository", "scopeMax", "supportedLanguages"], json.RootElement.EnumerateObject().Select(p => p.Name));
        Assert.False(json.RootElement.GetProperty("multiRepository").GetBoolean());
        Assert.Equal(ConversationScopeOptions.ContractMax, json.RootElement.GetProperty("scopeMax").GetInt32());
        Assert.Equal(["python", "javascript", "typescript", "tsx", "java", "c_sharp"],
            json.RootElement.GetProperty("supportedLanguages").EnumerateArray().Select(e => e.GetString()));
        Assert.DoesNotContain("index_id", body, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("indexId", body, StringComparison.OrdinalIgnoreCase);
    }

    [Fact]
    public async Task Multi_Mode_And_Scope_Max_Come_From_Configuration()
    {
        using var app = factory.With(rag: null, ("RAG_QUERY_API", "multi"), ("CONVERSATION_SCOPE_MAX", "3"));
        var client = await AuthTestClient.NewUserAsync(app);

        using var json = JsonDocument.Parse(await (await client.GetAsync("/api/config")).Content.ReadAsStringAsync());

        Assert.True(json.RootElement.GetProperty("multiRepository").GetBoolean());
        Assert.Equal(3, json.RootElement.GetProperty("scopeMax").GetInt32());
    }

    [Fact]
    public void Supported_Languages_Are_The_Contract_Enum()
    {
        var yaml = File.ReadAllText(Path.Combine(ContractsDir(), "openapi.yaml"));

        Assert.Contains($"enum: [{string.Join(", ", Application.Rag.RagLanguages.All)}]", yaml);
    }

    private static string ContractsDir()
    {
        for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir is not null; dir = dir.Parent)
        {
            var candidate = Path.Combine(dir.FullName, "contracts");
            if (File.Exists(Path.Combine(candidate, "openapi.yaml"))) return candidate;
        }
        throw new FileNotFoundException("contracts/openapi.yaml not found above " + AppContext.BaseDirectory);
    }
}
