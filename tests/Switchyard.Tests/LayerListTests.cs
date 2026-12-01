using System.Text.Json;

namespace Switchyard.Tests;

/// <summary>
/// Guards the layer list of the map, src/Switchyard/wwwroot/map/layers.json, and the image files that it names.
/// </summary>
public class LayerListTests
{
    private static readonly string MapFolder =
        Path.Combine(RepositoryPaths.Root, "src", "Switchyard", "wwwroot", "map");

    private static readonly Lazy<JsonDocument> List = new(
        () => JsonDocument.Parse(File.ReadAllText(Path.Combine(MapFolder, "layers.json"))));

    private static JsonElement Root => List.Value.RootElement;

    private static IEnumerable<JsonElement> Layers => Root.GetProperty("layers").EnumerateArray();

    private static string Text(JsonElement element, string name) => element.GetProperty(name).GetString()!;

    [Fact]
    public void LayerList_AfterFullRun_HasTheCanvasOf3840By2160()
    {
        JsonElement canvas = Root.GetProperty("canvas");

        Assert.Equal(3840, canvas.GetProperty("width").GetInt32());
        Assert.Equal(2160, canvas.GetProperty("height").GetInt32());
    }

    [Fact]
    public void LayerList_EachLayer_HasAnImageFileInsideTheMapFolder()
    {
        string folder = Path.GetFullPath(MapFolder) + Path.DirectorySeparatorChar;
        FileInfo basePicture = new(Path.Combine(MapFolder, Text(Root, "base")));

        Assert.True(basePicture.Exists && basePicture.Length > 0, "The base picture is missing or empty.");
        Assert.NotEmpty(Layers);
        foreach (JsonElement layer in Layers)
        {
            string image = Text(layer, "image");
            string path = Path.GetFullPath(Path.Combine(MapFolder, image.Replace('/', Path.DirectorySeparatorChar)));
            FileInfo file = new(path);

            Assert.StartsWith(folder, path, StringComparison.Ordinal);
            Assert.True(file.Exists && file.Length > 0, $"The image {image} of {Text(layer, "id")} is missing or empty.");
        }
    }

    [Fact]
    public void LayerList_EachLayer_LiesInsideTheCanvas()
    {
        int width = Root.GetProperty("canvas").GetProperty("width").GetInt32();
        int height = Root.GetProperty("canvas").GetProperty("height").GetInt32();

        foreach (JsonElement layer in Layers)
        {
            int x = layer.GetProperty("x").GetInt32();
            int y = layer.GetProperty("y").GetInt32();
            int w = layer.GetProperty("w").GetInt32();
            int h = layer.GetProperty("h").GetInt32();

            Assert.True(
                x >= 0 && y >= 0 && w > 0 && h > 0 && x + w <= width && y + h <= height,
                $"The layer {Text(layer, "id")} leaves the canvas.");
        }
    }

    [Fact]
    public void LayerList_EachLayer_HasAKnownBlendMode()
    {
        foreach (JsonElement layer in Layers)
        {
            Assert.Contains(Text(layer, "blend"), new[] { "lighter", "source-over" });
        }
    }

    [Theory]
    [InlineData("Nimbus")]
    [InlineData("Comet")]
    [InlineData("News")]
    [InlineData("Paradox")]
    [InlineData("Agency")]
    public void LayerList_EachStationLot_HasTheStatusLampAndTheLightBarInThreeColors(string lot)
    {
        HashSet<string> ids = Layers.Select(layer => Text(layer, "id")).ToHashSet();

        foreach (string part in new[] { "SM_Beacon", "SM_Terminal_LightBar" })
        {
            foreach (string color in new[] { "green", "amber", "red" })
            {
                Assert.Contains($"{lot}.{part}.{color}", ids);
            }
        }
    }

    [Theory]
    [InlineData("anthropic")]
    [InlineData("openai")]
    [InlineData("openrouter")]
    [InlineData("deepseek")]
    [InlineData("llamacpp")]
    public void LayerList_EachProvider_HasARobotOnEachHubPad(string provider)
    {
        HashSet<string> ids = Layers.Select(layer => Text(layer, "id")).ToHashSet();

        Assert.Contains(Root.GetProperty("providers").EnumerateArray(), p => Text(p, "id") == provider);
        for (int pad = 0; pad < 10; pad++)
        {
            Assert.Contains($"Hub.SM_Pad{pad}.{provider}.ready", ids);
        }
    }

    [Fact]
    public void LayerList_EachRouteId_IsTheEdgeOfALineLayer()
    {
        Dictionary<string, HashSet<string>> edges = new() { ["wide"] = [], ["thin"] = [] };
        foreach (JsonElement layer in Layers.Where(layer => Text(layer, "kind") == "line"))
        {
            edges[Text(layer, "width")].Add(Text(layer, "edge"));
        }

        JsonElement routes = Root.GetProperty("routes");
        List<(string Width, JsonElement Path)> paths = [];
        foreach (JsonProperty bay in routes.GetProperty("robot").EnumerateObject())
        {
            paths.AddRange(bay.Value.EnumerateObject().Select(lot => ("wide", lot.Value)));
        }

        foreach (string table in new[] { "data_in", "data_out" })
        {
            paths.AddRange(routes.GetProperty(table).EnumerateObject().Select(lot => ("thin", lot.Value)));
        }

        Assert.NotEmpty(paths);
        foreach ((string width, JsonElement path) in paths)
        {
            Assert.NotEqual(0, path.GetArrayLength());
            foreach (JsonElement id in path.EnumerateArray())
            {
                Assert.Contains(id.GetString()!, edges[width]);
            }
        }
    }

    [Fact]
    public void LayerList_Surfaces_HoldTheTerminalDisplayOfAllSixLots()
    {
        HashSet<string> lots = Root.GetProperty("surfaces").EnumerateArray()
            .Where(surface => Text(surface, "part") == "SM_Terminal_Display")
            .Select(surface => Text(surface, "lot"))
            .ToHashSet();

        Assert.Equal(new[] { "Agency", "Comet", "Hub", "News", "Nimbus", "Paradox" }, lots.Order());
    }

    [Theory]
    [InlineData("warm")]
    [InlineData("cold")]
    public void LayerList_WeatherBall_HasALightLayerForEachState(string state)
    {
        JsonElement layer = Layers.Single(l => Text(l, "id") == $"Nimbus.SM_WeatherBall.{state}");

        Assert.Equal("weather_light", Text(layer, "kind"));
        Assert.Equal("lighter", Text(layer, "blend"));
    }

    [Fact]
    public void LayerList_Machines_HoldTheFountainLoopAndNoCraneLoop()
    {
        HashSet<string> ids = Layers.Select(layer => Text(layer, "id")).ToHashSet();
        JsonElement fountain = Layers.Single(l => Text(l, "id") == "Park.Machine_Fountain.loop");

        Assert.DoesNotContain("Comet.Machine_Crane.loop", ids);
        Assert.Equal("source-over", Text(fountain, "blend"));
        Assert.True(fountain.GetProperty("frames").GetInt32() > 1, "The fountain loop needs more than one frame.");
        Assert.Contains(Root.GetProperty("lots").EnumerateArray(), lot => Text(lot, "id") == "Park");
    }

    [Theory]
    [InlineData("Paradox", "SM_Marquee_Board")]
    [InlineData("News", "SM_Marquee_LED")]
    public void LayerList_Surfaces_HoldTheSignBoardAboveTheDoor(string lot, string part)
    {
        JsonElement board = Root.GetProperty("surfaces").EnumerateArray()
            .Single(surface => Text(surface, "lot") == lot && Text(surface, "part") == part);

        Assert.Equal(9, board.GetProperty("top").GetArrayLength());
        Assert.Equal(9, board.GetProperty("bottom").GetArrayLength());
    }
}