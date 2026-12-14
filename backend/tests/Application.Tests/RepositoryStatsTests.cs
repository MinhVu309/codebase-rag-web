using Application.Repositories;
using Domain.Entities;
using Domain.Enums;

namespace Application.Tests;

public class RepositoryStatsTests
{
    private static RepositoryDto From(string? stats, IndexStatus status = IndexStatus.Ready) =>
        RepositoryDto.From(new CodeRepository { Status = status, Stats = stats }, activeIndexId: null);

    [Theory]
    [InlineData("""{"files":24,"chunks":412}""")]
    [InlineData("""{"chunks": 412, "files": 24}""")] // jsonb does not keep key order or spacing
    public void Stats_Stored_Before_V04_Still_Read(string stats)
    {
        var dto = From(stats);

        Assert.Equal((24, 412), (dto.Files, dto.Chunks));
        Assert.Null(dto.Languages);
        Assert.Null(dto.ParseFailures);
        Assert.Null(dto.FailureSamples);
        Assert.False(dto.Partial);
    }

    [Theory]
    [InlineData(IndexStatus.Ready, 1, true)]
    [InlineData(IndexStatus.Ready, 0, false)]
    [InlineData(IndexStatus.Failed, 1, false)]
    [InlineData(IndexStatus.Embedding, 1, false)]
    public void Partial_Means_Ready_With_Parse_Failures(IndexStatus status, int failures, bool partial) =>
        Assert.Equal(partial, From($$"""{"files":1,"chunks":1,"parseFailures":{{failures}}}""", status).Partial);

    [Theory]
    [InlineData(null)]
    [InlineData("null")]
    [InlineData("[1,2]")]
    [InlineData("\"text\"")]
    [InlineData("""{"files":"many"}""")]
    public void Missing_Or_Malformed_Stats_Read_As_Empty(string? stats)
    {
        var dto = From(stats);

        Assert.Null(dto.Files);
        Assert.Null(dto.Chunks);
        Assert.Null(dto.Languages);
        Assert.False(dto.Partial);
    }
}
