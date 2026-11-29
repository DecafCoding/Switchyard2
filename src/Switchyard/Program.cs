var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

app.UseStaticFiles();

app.Run();

/// <summary>
/// The entry point of the Switchyard app. It is partial and public so that a test can start the app.
/// </summary>
public partial class Program;