namespace Switchyard.Tests;

/// <summary>
/// Guards the folders of the layout decision in docs/architecture.html.
/// </summary>
public class LayoutTests
{
    [Theory]
    [InlineData("src/Switchyard/Features/Weather")]
    [InlineData("src/Switchyard/Features/GitHub")]
    [InlineData("src/Switchyard/Features/News")]
    [InlineData("src/Switchyard/Features/Video")]
    [InlineData("src/Switchyard/Features/Digest")]
    [InlineData("src/Switchyard/Features/Briefing")]
    [InlineData("src/Switchyard/Features/Status")]
    [InlineData("src/Switchyard/Features/Configuration")]
    [InlineData("src/Switchyard/Features/Map")]
    [InlineData("src/Switchyard/Shared/Providers")]
    [InlineData("src/Switchyard/Shared/Scheduling")]
    [InlineData("src/Switchyard/Shared/State")]
    [InlineData("src/Switchyard/Shared/Data")]
    [InlineData("src/Switchyard/Shared/Config")]
    [InlineData("src/Switchyard/wwwroot/map")]
    [InlineData("art")]
    [InlineData("deploy")]
    public void Root_AfterSkeleton_HasEachFolderOfTheLayoutDecision(string folder)
    {
        string path = Path.Combine(RepositoryPaths.Root, folder.Replace('/', Path.DirectorySeparatorChar));

        Assert.True(Directory.Exists(path), $"The folder {folder} is missing.");
    }
}