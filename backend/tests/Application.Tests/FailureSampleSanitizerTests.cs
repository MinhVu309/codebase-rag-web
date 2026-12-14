using Application.Rag;
using Application.Repositories;

namespace Application.Tests;

public class FailureSampleSanitizerTests
{
    [Theory]
    [InlineData("src/app.py", "src/app.py")]
    [InlineData(@"src\pkg\Broken.cs", "src/pkg/Broken.cs")]
    [InlineData("src/\u0000a\r\n\tb\u007f.py", "src/ab.py")]
    [InlineData("src/\u202Egnp.exe", "src/gnp.exe")]   // bidi override would reverse what the user reads
    [InlineData("v1..2.md", "v1..2.md")]                // ".." inside a name is not a segment
    [InlineData("..hidden/a.py", "..hidden/a.py")]
    [InlineData("src/~backup.py", "src/~backup.py")]    // only a leading "~" means a home directory
    [InlineData("thư mục/tệp.py", "thư mục/tệp.py")]
    public void Path_Is_Normalized(string input, string expected) =>
        Assert.Equal(expected, FailureSampleSanitizer.SanitizePath(input));

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("/")]
    [InlineData("./")]
    [InlineData("\u0001\u0002")]
    [InlineData("..")]
    [InlineData("../secret")]
    [InlineData("/home/x/a.py")]                        // absolute: a server path must not show up as "home/x/a.py"
    [InlineData("/etc/passwd")]
    [InlineData("//server/share/a.py")]
    [InlineData(@"\\server\share\a.py")]
    [InlineData(@"\abs\a.py")]
    [InlineData("\u0001/home/x/a.py")]
    [InlineData("src/../../secret")]
    [InlineData(@"src\..\secret")]
    [InlineData("src/.\u0000./secret")]                 // removing the control character must not create ".."
    [InlineData(@"C:\Users\me\a.py")]
    [InlineData("c:/a.py")]
    [InlineData("C:a.py")]
    [InlineData("/C:/a.py")]
    [InlineData("src/D:/a.py")]
    [InlineData("~/secret")]
    [InlineData("~root/secret")]
    [InlineData("/~/secret")]
    [InlineData("./~/secret")]
    [InlineData("\u0001~/secret")]
    public void Unsafe_Path_Is_Rejected(string? input) =>
        Assert.Null(FailureSampleSanitizer.SanitizePath(input));

    [Fact]
    public void Path_Is_Cut_To_300_Characters()
    {
        var path = FailureSampleSanitizer.SanitizePath(new string('a', 500));

        Assert.Equal(new string('a', 300), path);
    }

    [Fact]
    public void Cut_Never_Splits_A_Surrogate_Pair_Or_Leaves_A_Parent_Segment()
    {
        var emoji = FailureSampleSanitizer.SanitizePath(new string('a', 299) + "\U0001F600.py");
        Assert.Equal(new string('a', 299), emoji);

        // 297 chars + "/..x": the cut at 300 would end in "/..".
        Assert.Null(FailureSampleSanitizer.SanitizePath(new string('a', 297) + "/..x"));
    }

    [Fact]
    public void At_Most_20_Usable_Samples_Are_Kept()
    {
        var samples = new[] { new RagIndexFileFailure("../x", "python", "PARSER_ERROR") } // dropped, does not use a slot
            .Concat(Enumerable.Range(1, 30).Select(i => new RagIndexFileFailure($"f{i}.py", "python", "PARSER_ERROR")));

        var result = FailureSampleSanitizer.Sanitize(samples);

        Assert.Equal(FailureSampleSanitizer.MaxSamples, result.Count);
        Assert.Equal("f1.py", result[0].Path);
        Assert.Equal("f20.py", result[^1].Path);
    }

    [Fact]
    public void Unknown_Language_And_Code_Are_Kept_As_Strings()
    {
        var result = FailureSampleSanitizer.Sanitize(
            [new RagIndexFileFailure("a.cbl", "cobol", "NEW_CODE"), new RagIndexFileFailure("b", null, "X\u0000Y")]);

        Assert.Equal([new FailureSampleDto("a.cbl", "cobol", "NEW_CODE"), new FailureSampleDto("b", null, "XY")], result);
    }
}
