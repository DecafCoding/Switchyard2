namespace Switchyard.Tests;

/// <summary>
/// Finds the folders of the repository from the folder that holds the test binaries.
/// </summary>
public static class RepositoryPaths
{
    private static readonly Lazy<string> RootFolder = new(FindRoot);

    /// <summary>The repository root: the first folder above the test binaries that holds the solution file.</summary>
    public static string Root => RootFolder.Value;

    private static string FindRoot()
    {
        for (DirectoryInfo? dir = new(AppContext.BaseDirectory); dir is not null; dir = dir.Parent)
        {
            if (File.Exists(Path.Combine(dir.FullName, "Switchyard.sln"))
                || File.Exists(Path.Combine(dir.FullName, "Switchyard.slnx")))
            {
                return dir.FullName;
            }
        }

        throw new DirectoryNotFoundException(
            $"No folder above {AppContext.BaseDirectory} holds Switchyard.sln or Switchyard.slnx.");
    }
}