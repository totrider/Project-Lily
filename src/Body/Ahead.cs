using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>
/// Loads her pictures before she appears, on the engine's loading threads, and keeps the small ones (finds, food, tools), so
/// nothing waits for a file later. With <see cref="Save"/> (the settings sheet's "Save memory") only what she cannot do without is
/// loaded ahead, and nothing that can be read again is kept.
/// </summary>
public static class Ahead
{
    const string File = "user://settings.cfg", Section = "display", Key = "save_memory";

    static readonly HashSet<string> _asked = new();
    static readonly Dictionary<string, Texture2D?> _kept = new();

    /// <summary>True when the user wants her to use less memory rather than answer faster.</summary>
    public static bool Save { get; private set; }

    /// <summary>How many pictures are kept (for the self-test).</summary>
    public static int Kept => _kept.Count;

    /// <summary>Reads the user's choice.</summary>
    public static void Load()
    {
        var cfg = new ConfigFile();
        Save = cfg.Load(File) == Error.Ok && (bool)cfg.GetValue(Section, Key, false);
    }

    /// <summary>Changes and remembers it. What is kept goes at once; loading ahead starts or stops with her next start.</summary>
    public static void Set(bool save)
    {
        Save = save;
        if (save) _kept.Clear();
        var cfg = new ConfigFile();
        cfg.Load(File);
        cfg.SetValue(Section, Key, save);
        cfg.Save(File);
    }

    /// <summary>Asks for every picture of a folder. <see cref="Take"/> then hands them out. Does nothing without a real
    /// graphics driver: the headless one cannot make textures on several threads.</summary>
    public static void Ask(string folder)
    {
        if (DisplayServer.GetName() == "headless") return;
        // (no asking whether each is there, nor ResourceLoader.ListDirectory: both open a file per picture, seconds in all)
        foreach (var file in DirAccess.GetFilesAt(folder).Select(f => f.TrimSuffix(".import")).Where(f => f.EndsWith(".png")).Distinct())
            if (!(Save && file.StartsWith("find")) && ResourceLoader.LoadThreadedRequest($"{folder}/{file}") == Error.Ok)
                _asked.Add($"{folder}/{file}");
    }

    /// <summary>Asks for these pictures; the ones that are kept already, or are not there, are passed over.</summary>
    public static void Ask(IEnumerable<string> paths)
    {
        if (DisplayServer.GetName() == "headless") return;
        foreach (var path in paths)
            if (!_kept.ContainsKey(path) && !_asked.Contains(path) && ResourceLoader.Exists(path) && ResourceLoader.LoadThreadedRequest(path) == Error.Ok)
                _asked.Add(path);
    }

    /// <summary>With "Save memory", once her own frames are taken: whatever else was asked for is let go again.</summary>
    public static void DropRest()
    {
        if (!Save) return;
        foreach (var path in _asked) ResourceLoader.LoadThreadedGet(path)?.Dispose();
        _asked.Clear();
    }

    /// <summary>A picture that is there: the one asked for (waits for it if need be), else loaded now.</summary>
    public static Texture2D Take(string path) =>
        _asked.Remove(path) && ResourceLoader.LoadThreadedGet(path) is Texture2D ready ? ready : GD.Load<Texture2D>(path);

    /// <summary>A small picture, kept once it has been loaded; null if there is none.</summary>
    public static Texture2D? Picture(string path)
    {
        if (_kept.TryGetValue(path, out var kept)) return kept;
        var picture = ResourceLoader.Exists(path) ? Take(path) : null;
        if (!Save) _kept[path] = picture;
        return picture;
    }

    /// <summary>Lets go of everything (when the program ends, before the engine does).</summary>
    public static void Clear()
    {
        _kept.Clear();
        _asked.Clear();
    }
}
