using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>
/// Her skills (assets/data/skills.json) and the experience in each, saved in user://skills.json. Digging is not saved here:
/// its experience is her collection's (<see cref="Collection.Xp"/>), so it is asked for there (<see cref="Brain.SkillXp"/>).
/// </summary>
public sealed class Skills
{
    public const string DataPath = "res://assets/data/skills.json";
    public const string Digging = "digging", Cooking = "cooking", Adventuring = "adventuring", Crafting = "crafting",
        Combat = "combat", Scavenging = "scavenging",
        Fishing = "fishing";

    public sealed record Skill(string Id, string Name, string How, IReadOnlyDictionary<string, double> Acts);

    public IReadOnlyList<Skill> All => _all;
    readonly List<Skill> _all = new();
    public string[] Up { get; private set; } = Array.Empty<string>();

    readonly string _path;
    readonly Dictionary<string, double> _xp = new();

    public Skills(string path = "user://skills.json")
    {
        _path = path;
        ReadData();
        if (!FileAccess.FileExists(path)) return;
        var saved = Json.ParseString(FileAccess.GetFileAsString(path));
        if (saved.VariantType != Variant.Type.Dictionary) return;
        foreach (var (k, v) in saved.AsGodotDictionary()) _xp[k.AsString()] = v.AsDouble();
    }

    void ReadData()
    {
        if (!FileAccess.FileExists(DataPath)) return;
        var root = Json.ParseString(FileAccess.GetFileAsString(DataPath)).AsGodotDictionary();
        if (root.ContainsKey("up")) Up = root["up"].AsGodotArray().Select(v => v.AsString()).ToArray();
        foreach (var item in root["skills"].AsGodotArray())
        {
            var d = item.AsGodotDictionary();
            var acts = new Dictionary<string, double>();
            if (d.ContainsKey("acts"))
                foreach (var (k, v) in d["acts"].AsGodotDictionary()) acts[k.AsString()] = v.AsDouble();
            _all.Add(new Skill(d["id"].AsString(), d["name"].AsString(), d["how"].AsString(), acts));
        }
        _all.Sort((a, b) => string.Compare(a.Name, b.Name, StringComparison.OrdinalIgnoreCase));        // as they are listed
    }

    public Skill? Find(string id) => _all.FirstOrDefault(s => s.Id == id);
    public double Xp(string id) => _xp.GetValueOrDefault(id);

    public void Add(string id, double amount)
    {
        if (amount <= 0) return;
        _xp[id] = Xp(id) + amount;
        Save();
    }

    /// <summary>Debug: sets a skill's experience outright.</summary>
    public void Set(string id, double amount)
    {
        _xp[id] = Math.Max(0, amount);
        Save();
    }

    void Save()
    {
        var d = new Godot.Collections.Dictionary();
        foreach (var (k, v) in _xp.OrderBy(x => x.Key)) d[k] = Math.Round(v, 2);
        using var f = FileAccess.Open(_path, FileAccess.ModeFlags.Write);
        f?.StoreString(Json.Stringify(d, "  "));
    }
}
