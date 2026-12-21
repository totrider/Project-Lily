using System;
using System.Collections.Generic;
using System.Linq;
using System.Net.Http;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;

namespace Lily.Behavior;

// What is known about a Steam game, and where it comes from: Steam's own appmanifest files on this computer (which game a
// program belongs to), and a one-time look-up of the game's user tags (only with the user's tick; only the app id leaves).
// No Godot here on purpose: its HttpClient and FileAccess would clash with the ones used.

/// <summary>A game's name, its Steam genres (a comma-separated list) and its user tags with the number of votes each has.</summary>
public sealed record SteamAppTags(string Name, string Genre, IReadOnlyDictionary<string, int> Tags);

/// <summary>Somewhere a game's tags can be looked up. Null = nothing known about that app id.</summary>
public interface IGameLookup
{
    string Name { get; }
    Task<SteamAppTags?> FindAsync(int appId, CancellationToken cancel);
}

/// <summary>A pretend source for tests: no network. Answers from <see cref="Apps"/>, counts what it was asked.</summary>
public sealed class GameLookupFake : IGameLookup
{
    public string Name => "the fake shelf";
    public readonly Dictionary<int, SteamAppTags> Apps = new();
    public readonly List<int> Asked = new();
    public bool Fails;

    public Task<SteamAppTags?> FindAsync(int appId, CancellationToken cancel)
    {
        Asked.Add(appId);
        if (Fails) throw new HttpRequestException("no network in the fake");
        return Task.FromResult(Apps.TryGetValue(appId, out var app) ? app : null);
    }
}

/// <summary>
/// SteamSpy's public interface (no key, no account) for one app id: its name, genres and user tags with votes. Steam's own store
/// interface only has coarse genres. The service asks for one request a second and is run by one person: any failure just means
/// she tries again later and guesses meanwhile.
/// </summary>
public sealed class GameLookupSteamSpy : IGameLookup
{
    static readonly HttpClient Http = MakeClient();

    static HttpClient MakeClient()
    {
        var c = new HttpClient(new SocketsHttpHandler { ConnectTimeout = TimeSpan.FromSeconds(4) }) { Timeout = TimeSpan.FromSeconds(10) };
        c.DefaultRequestHeaders.UserAgent.ParseAdd("LilyDesktopCompanion/0.1 (desktop companion; looks up one game's tags once)");
        return c;
    }

    public string Name => "SteamSpy";
    public string Api { get; set; } = "https://steamspy.com/api.php";

    public async Task<SteamAppTags?> FindAsync(int appId, CancellationToken cancel)
    {
        using var response = await Http.GetAsync($"{Api}?request=appdetails&appid={appId}", cancel);
        response.EnsureSuccessStatusCode();
        return Parse(await response.Content.ReadAsStringAsync(cancel));
    }

    /// <summary>Reads an answer: {"name": ..., "genre": "Action, Indie", "tags": {"Mining": 123, ...}}. An empty tag list comes as [].</summary>
    public static SteamAppTags? Parse(string json)
    {
        using var doc = JsonDocument.Parse(json);
        var root = doc.RootElement;
        if (root.ValueKind != JsonValueKind.Object) return null;
        string Text(string key) => root.TryGetProperty(key, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? "" : "";
        var tags = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
        if (root.TryGetProperty("tags", out var list) && list.ValueKind == JsonValueKind.Object)
            foreach (var tag in list.EnumerateObject())
                tags[tag.Name] = tag.Value.ValueKind == JsonValueKind.Number && tag.Value.TryGetInt32(out var votes) ? votes : 0;
        var name = Text("name");
        return name.Length == 0 && tags.Count == 0 ? null : new SteamAppTags(name, Text("genre"), tags);
    }
}

/// <summary>
/// Which Steam game a program is: Steam keeps a file for every installed game (steamapps/appmanifest_&lt;id&gt;.acf) with its app id, its
/// name and the folder it is installed in (steamapps/common/&lt;folder&gt;). A program running from such a folder is found by that
/// folder. Read from disk only, nothing is asked of Steam or the network.
/// </summary>
public static class SteamManifests
{
    public readonly record struct App(int Id, string Name, string InstallDir);

    static readonly Regex Pair = new("\"(appid|name|installdir)\"\\s+\"([^\"]*)\"", RegexOptions.IgnoreCase | RegexOptions.Compiled);
    static readonly Dictionary<string, (DateTime At, Dictionary<string, App> ByDir)> Scans = new(StringComparer.OrdinalIgnoreCase);

    /// <summary>The clock (tests change it): a library folder is read again when a game was not found in it and the last read is older than <see cref="RescanSeconds"/>.</summary>
    public static Func<DateTime> Now { get; set; } = () => DateTime.UtcNow;
    public const double RescanSeconds = 30;

    public static void Forget() => Scans.Clear();

    /// <summary>The game whose install folder this program runs from, or null (not in a Steam library, or no manifest for the folder).</summary>
    public static App? FromPath(string exePath)
    {
        if (string.IsNullOrEmpty(exePath)) return null;
        var parts = exePath.Replace('/', '\\').Split('\\');
        for (var i = 0; i + 2 < parts.Length; i++)
        {
            if (!parts[i].Equals("steamapps", StringComparison.OrdinalIgnoreCase) || !parts[i + 1].Equals("common", StringComparison.OrdinalIgnoreCase)) continue;
            var library = string.Join("\\", parts.Take(i + 1));
            var folder = parts[i + 2];
            if (!Scans.TryGetValue(library, out var scan) || (!scan.ByDir.ContainsKey(folder) && (Now() - scan.At).TotalSeconds > RescanSeconds))
                Scans[library] = scan = (Now(), Scan(library));
            return scan.ByDir.TryGetValue(folder, out var app) ? app : null;
        }
        return null;
    }

    static Dictionary<string, App> Scan(string library)
    {
        var found = new Dictionary<string, App>(StringComparer.OrdinalIgnoreCase);
        try
        {
            foreach (var file in System.IO.Directory.EnumerateFiles(library, "appmanifest_*.acf"))
            {
                string text;
                try { text = System.IO.File.ReadAllText(file); }
                catch (Exception) { continue; }                              // (Steam was writing it)
                string? id = null, name = null, dir = null;
                foreach (Match m in Pair.Matches(text))
                {
                    var key = m.Groups[1].Value.ToLowerInvariant();
                    if (key == "appid") id ??= m.Groups[2].Value;
                    else if (key == "name") name ??= m.Groups[2].Value;
                    else dir ??= m.Groups[2].Value;
                }
                if (int.TryParse(id, out var appId) && !string.IsNullOrEmpty(dir)) found[dir] = new App(appId, name ?? dir, dir);
            }
        }
        catch (Exception) { }                                                // (no such folder, no permission)
        return found;
    }
}
