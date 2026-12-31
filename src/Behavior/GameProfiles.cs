using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using Godot;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// What a game in front is like, from assets/data/game_tags.json: one shared vocabulary of tags that finds carry and games get
/// (from Steam's user tags, or a guess from the words of the title). A game's favours are the finds that fit its tags best.
/// </summary>
public sealed class GameTags
{
    public const string DataPath = "res://assets/data/game_tags.json";

    readonly Dictionary<string, string[]> _steam = new(StringComparer.OrdinalIgnoreCase), _categories = new(StringComparer.OrdinalIgnoreCase),
        _finds = new(StringComparer.OrdinalIgnoreCase), _keywords = new(StringComparer.OrdinalIgnoreCase);
    HashSet<string> _emulators = new(StringComparer.OrdinalIgnoreCase), _notGames = new(StringComparer.OrdinalIgnoreCase), _software = new(StringComparer.OrdinalIgnoreCase);
    string[] _folders = Array.Empty<string>();

    /// <summary>Digging rate and rarity luck of a game whose tags are known; and of one she only guessed at.</summary>
    public double Boost { get; private set; } = 4;
    public double Luck { get; private set; } = 1.3;
    public double GuessBoost { get; private set; } = 3;
    public double GuessLuck { get; private set; } = 1.1;
    /// <summary>At most this many finds are favoured, and a game keeps this many tags (those with at least Share of the best one's weight).</summary>
    public int MaxFavours { get; private set; } = 40;
    public int MaxTags { get; private set; } = 4;
    public double Share { get; private set; } = 0.2;
    /// <summary>A game that was looked up and had nothing is looked up again after this many days; after a failed look-up she waits this many minutes.</summary>
    public int RefreshDays { get; private set; } = 30;
    public int RetryMinutes { get; private set; } = 10;

    static string[] Strings(Godot.Collections.Dictionary e, string key) =>
        e.ContainsKey(key) ? e[key].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();

    static void ReadMap(Godot.Collections.Dictionary d, string key, Dictionary<string, string[]> into)
    {
        if (!d.ContainsKey(key)) return;
        foreach (var (k, v) in d[key].AsGodotDictionary()) into[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
    }

    public static GameTags Load(string path = DataPath)
    {
        var t = new GameTags();
        if (!FileAccess.FileExists(path)) return t;
        var d = Json.ParseString(FileAccess.GetFileAsString(path)).AsGodotDictionary();
        ReadMap(d, "steam", t._steam);
        ReadMap(d, "categories", t._categories);
        ReadMap(d, "finds", t._finds);
        ReadMap(d, "keywords", t._keywords);
        t._emulators = new HashSet<string>(Strings(d, "emulators"), StringComparer.OrdinalIgnoreCase);
        t._notGames = new HashSet<string>(Strings(d, "not_games"), StringComparer.OrdinalIgnoreCase);
        t._software = new HashSet<string>(Strings(d, "software"), StringComparer.OrdinalIgnoreCase);
        t._folders = Strings(d, "folders").Select(f => f.Replace('/', '\\').ToLowerInvariant()).ToArray();
        if (d.ContainsKey("settings"))
        {
            var s = d["settings"].AsGodotDictionary();
            double Num(string key, double or) => s.ContainsKey(key) ? s[key].AsDouble() : or;
            t.Boost = Num("boost", t.Boost);
            t.Luck = Num("luck", t.Luck);
            t.GuessBoost = Num("guess_boost", t.GuessBoost);
            t.GuessLuck = Num("guess_luck", t.GuessLuck);
            t.MaxFavours = Math.Max(1, (int)Num("max_favours", t.MaxFavours));
            t.MaxTags = Math.Max(1, (int)Num("tags", t.MaxTags));
            t.Share = Math.Clamp(Num("share", t.Share), 0, 1);
            t.RefreshDays = Math.Max(1, (int)Num("refresh_days", t.RefreshDays));
            t.RetryMinutes = Math.Max(1, (int)Num("retry_minutes", t.RetryMinutes));
        }
        return t;
    }

    /// <summary>The tags of a find: those of its category and its own.</summary>
    public IReadOnlyList<string> Of(Finds.Find find)
    {
        var tags = new List<string>();
        if (_categories.TryGetValue(find.Category, out var c)) tags.AddRange(c);
        if (_finds.TryGetValue(find.Id, out var own)) tags.AddRange(own.Where(t => !tags.Contains(t)));
        return tags;
    }

    public bool IsEmulator(string program) => program.Length > 0 && _emulators.Contains(program);
    public bool IsNotGame(string program) => program.Length > 0 && _notGames.Contains(program);
    /// <summary>Does the program run from a folder where games are installed (a Steam, Epic, GOG... library)?</summary>
    public bool IsGameFolder(string path) =>
        path.Length > 0 && path.Replace('/', '\\').ToLowerInvariant() is var p && _folders.Any(p.Contains);
    /// <summary>Steam genres that mean the app is not a game: only when every genre it has is one of them.</summary>
    public bool IsSoftware(string genre)
    {
        var genres = genre.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
        return genres.Length > 0 && genres.All(_software.Contains);
    }

    /// <summary>The strongest tags of a weighted set: at least <see cref="Share"/> of the best one's weight, at most <see cref="MaxTags"/>.</summary>
    List<string> Strongest(Dictionary<string, double> score)
    {
        if (score.Count == 0) return new List<string>();
        var best = score.Values.Max();
        return score.Where(s => s.Value >= best * Share).OrderByDescending(s => s.Value).ThenBy(s => s.Key, StringComparer.Ordinal).Take(MaxTags).Select(s => s.Key).ToList();
    }

    /// <summary>A game's tags from its Steam user tags: each votes for what it maps to, by its share of the most voted tag; the tags that count most.</summary>
    public List<string> FromSteam(IReadOnlyDictionary<string, int> votes)
    {
        var top = votes.Count == 0 ? 0 : votes.Values.Max();
        var score = new Dictionary<string, double>();
        if (top <= 0) return new List<string>();
        foreach (var (name, count) in votes.OrderByDescending(v => v.Value).Take(15))
            if (_steam.TryGetValue(name.Trim(), out var mapped))
                foreach (var tag in mapped) score[tag] = score.GetValueOrDefault(tag) + count / (double)top;
        return Strongest(score);
    }

    /// <summary>A guess from the words of a window title and program name: every keyword that occurs votes for its tags.</summary>
    public List<string> Guess(string title, string program)
    {
        var text = $"{title} {program}".ToLowerInvariant();
        var score = new Dictionary<string, double>();
        foreach (var (word, mapped) in _keywords)
            if (text.Contains(word.ToLowerInvariant()))
                foreach (var tag in mapped) score[tag] = score.GetValueOrDefault(tag) + 1;
        return Strongest(score);
    }

    /// <summary>The finds that fit these tags best (the first tag counts most), at most <see cref="MaxFavours"/>. A weapon is never one: it is forged, not dug up.</summary>
    public List<string> Favours(Finds finds, IReadOnlyList<string> tags)
    {
        if (tags.Count == 0) return new List<string>();
        var weight = tags.Select((t, i) => (t, w: tags.Count - i)).ToDictionary(x => x.t, x => x.w);
        return finds.All.Where(f => !f.Made && !f.Sky)
            .Select(f => (f.Id, Score: Of(f).Sum(t => weight.GetValueOrDefault(t))))
            .Where(x => x.Score > 0)
            .OrderByDescending(x => x.Score).ThenBy(x => x.Id, StringComparer.Ordinal)
            .Take(MaxFavours).Select(x => x.Id).ToList();
    }
}

/// <summary>What she thinks of a game in front: its tags and where they came from ("steam", "manual", "guess"), how much more often she
/// digs, her luck with the rarities, and the finds that are likelier.</summary>
public sealed record GameProfile(string Key, string Name, IReadOnlyList<string> Tags, string Source, double Boost, double Luck, IReadOnlyCollection<string> Favours);

/// <summary>
/// The games she has learned about, kept in her user data folder (game_profiles.json) so each is looked up once: key
/// "steam:&lt;app id&gt;" or "prog:&lt;program&gt;" (lower case). The file can be edited by hand; an entry with the source "manual" is never overwritten.
/// </summary>
public sealed class GameProfileCache
{
    public const string DefaultFile = "user://game_profiles.json";
    public const string Manual = "manual", Steam = "steam", GameKind = "game", SoftwareKind = "software";

    /// <summary>Kind: "game" or "software" (a Steam app that is no game). Checked: the day it was looked up.</summary>
    public sealed record Entry(string Name, string[] Tags, string Source, string Checked, string Kind = GameKind);

    readonly string _file;
    readonly Dictionary<string, Entry> _games = new(StringComparer.OrdinalIgnoreCase);

    public GameProfileCache(string file = DefaultFile)
    {
        _file = file;
        if (!FileAccess.FileExists(file)) return;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(file));
        if (parsed.VariantType != Variant.Type.Dictionary) return;
        var d = parsed.AsGodotDictionary();
        if (!d.ContainsKey("games") || d["games"].VariantType != Variant.Type.Dictionary) return;
        foreach (var (k, v) in d["games"].AsGodotDictionary())
        {
            if (v.VariantType != Variant.Type.Dictionary) continue;
            var e = v.AsGodotDictionary();
            string Text(string key, string or) => e.ContainsKey(key) ? e[key].AsString() : or;
            var tags = e.ContainsKey("tags") ? e["tags"].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();
            _games[k.AsString()] = new Entry(Text("name", ""), tags, Text("source", Manual), Text("checked", ""), Text("kind", GameKind));
        }
    }

    public int Count => _games.Count;
    public Entry? Get(string key) => _games.TryGetValue(key, out var e) ? e : null;

    public void Put(string key, Entry entry)
    {
        _games[key] = entry;
        Save();
    }

    /// <summary>Empties it and deletes the file.</summary>
    public void Clear()
    {
        _games.Clear();
        if (FileAccess.FileExists(_file)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(_file));
    }

    void Save()
    {
        var games = new Godot.Collections.Dictionary();
        foreach (var (k, e) in _games.OrderBy(g => g.Key, StringComparer.Ordinal))
            games[k] = new Godot.Collections.Dictionary
            {
                ["name"] = e.Name, ["tags"] = new Godot.Collections.Array(e.Tags.Select(t => (Variant)t).ToArray()),
                ["source"] = e.Source, ["checked"] = e.Checked, ["kind"] = e.Kind,
            };
        using var f = FileAccess.Open(_file, FileAccess.ModeFlags.Write);
        f?.StoreString(Json.Stringify(new Godot.Collections.Dictionary
        {
            ["_about"] = "Games she has learned about: 'steam:<app id>' or 'prog:<program>' -> tags (see game_tags.json). Edit by hand if she got one wrong and set 'source' to 'manual': she never overwrites that.",
            ["games"] = games,
        }, "  "));
    }
}

/// <summary>Whether she may look up a game's Steam tags (the app id is sent to SteamSpy, once per game). Off until the user ticks it: settings.cfg, [games].</summary>
public sealed class GameSettings
{
    public const string DefaultFile = "user://settings.cfg";
    public bool Lookup;

    public static GameSettings Load(string file = DefaultFile)
    {
        var cfg = new ConfigFile();
        cfg.Load(file);
        return new GameSettings { Lookup = (bool)cfg.GetValue("games", "lookup", false) };
    }

    public void Save(string file = DefaultFile)
    {
        var cfg = new ConfigFile();
        cfg.Load(file);
        cfg.SetValue("games", "lookup", Lookup);
        cfg.Save(file);
    }
}

/// <summary>
/// Works out what the game in front is like. A program running from a Steam library folder is a Steam game (its app id from the
/// manifest files); an emulator or a program in another game folder is a game too. Order: a hand-made entry for the program,
/// the learned (or hand-made) tags of the Steam game, else a guess from the title; a Steam game that is not known yet is
/// looked up once, in the background, if she may, and kept. Nothing is sent but the app id.
/// </summary>
public sealed class GameProfiles
{
    public GameTags Tags { get; }
    public GameProfileCache Cache { get; }
    public IGameLookup? Lookup { get; set; }
    public Func<bool> MayLookUp { get; set; } = () => false;
    public Func<DateTime> Today { get; set; } = () => DateTime.UtcNow;

    /// <summary>A game's tags were looked up and kept (its key). Raised on the main thread.</summary>
    public event Action<string>? Learned;
    /// <summary>What happened last (for the debug window).</summary>
    public string LastNote { get; private set; } = "nothing looked up yet";

    readonly HashSet<string> _pending = new();
    readonly Dictionary<string, DateTime> _retryAt = new();
    public int Pending => _pending.Count;

    public GameProfiles(GameTags tags, GameProfileCache cache)
    {
        Tags = tags;
        Cache = cache;
    }

    /// <summary>Is this window a game she can tell by itself (not a program she knows to be no game)? Asks nobody anything.</summary>
    public bool IsGame(WindowInfo info)
    {
        if (Tags.IsNotGame(info.Program)) return false;
        if (SteamManifests.FromPath(info.Path) is { } app) return Cache.Get("steam:" + app.Id)?.Kind != GameProfileCache.SoftwareKind;
        return Tags.IsEmulator(info.Program) || Tags.IsGameFolder(info.Path);
    }

    /// <summary>What the game in front is like, or null (not a game she can tell, or a Steam app that is no game). May start a one-time look-up.</summary>
    public GameProfile? Resolve(WindowInfo info, Finds finds)
    {
        if (Tags.IsNotGame(info.Program)) return null;
        var program = "prog:" + info.Program.ToLowerInvariant();
        if (info.Program.Length > 0 && Cache.Get(program) is { Tags.Length: > 0 } mine) return Make(program, mine.Name.Length > 0 ? mine.Name : info.Program, mine.Tags, mine.Source, finds);
        if (SteamManifests.FromPath(info.Path) is { } app)
        {
            var key = "steam:" + app.Id;
            var known = Cache.Get(key);
            if (known?.Kind == GameProfileCache.SoftwareKind) return null;
            if (known is { Tags.Length: > 0 }) return Make(key, known.Name.Length > 0 ? known.Name : app.Name, known.Tags, known.Source, finds);
            if (known == null || Stale(known)) Ask(key, app);
            return Make(key, app.Name, Tags.Guess(info.Title, $"{app.Name} {info.Program}"), "guess", finds);
        }
        if (Tags.IsEmulator(info.Program)) return Make("emulator:" + program, info.Program, Tags.Guess(info.Title, ""), "guess", finds);
        if (Tags.IsGameFolder(info.Path)) return Make(program, info.Program, Tags.Guess(info.Title, info.Program), "guess", finds);
        return null;
    }

    GameProfile Make(string key, string name, IReadOnlyList<string> tags, string source, Finds finds)
    {
        var guessed = source == "guess" || tags.Count == 0;
        return new GameProfile(key, name, tags, source, guessed ? Tags.GuessBoost : Tags.Boost, guessed ? Tags.GuessLuck : Tags.Luck, Tags.Favours(finds, tags));
    }

    // a game that was looked up and had nothing is tried again after a while
    bool Stale(GameProfileCache.Entry e) =>
        e.Tags.Length == 0 && e.Source != GameProfileCache.Manual && DateTime.TryParse(e.Checked, out var day) && (Today() - day).TotalDays > Tags.RefreshDays;

    void Ask(string key, SteamManifests.App app)
    {
        if (Lookup == null || !MayLookUp() || _pending.Contains(key)) return;
        if (_retryAt.TryGetValue(key, out var at) && Today() < at) return;
        _pending.Add(key);
        _ = Learn(key, app);
    }

    async Task Learn(string key, SteamManifests.App app)
    {
        try
        {
            await Task.Yield();                                    // the answer is always handled after the caller is done
            var found = await Lookup!.FindAsync(app.Id, CancellationToken.None);
            var tags = found == null ? new List<string>() : Tags.FromSteam(found.Tags);
            var kind = found != null && Tags.IsSoftware(found.Genre) ? GameProfileCache.SoftwareKind : GameProfileCache.GameKind;
            var name = found is { Name.Length: > 0 } ? found.Name : app.Name;
            if (Cache.Get(key) is not { Source: GameProfileCache.Manual })
                Cache.Put(key, new GameProfileCache.Entry(name, tags.ToArray(), GameProfileCache.Steam, Today().ToString("yyyy-MM-dd"), kind));
            LastNote = $"{name} ({key}): " + (kind == GameProfileCache.SoftwareKind ? "no game, software" : tags.Count > 0 ? "tags " + string.Join(", ", tags) : "no tags she knows");
            Learned?.Invoke(key);
        }
        catch (Exception e)
        {
            _retryAt[key] = Today().AddMinutes(Tags.RetryMinutes);
            LastNote = $"{key}: the look-up failed ({e.Message}); she guesses and tries again in {Tags.RetryMinutes} minutes";
        }
        finally { _pending.Remove(key); }
    }
}
