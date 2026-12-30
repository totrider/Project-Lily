using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>
/// What a scene has promised her and not handed over yet (user://owed.json). Settled when the scene starts and saved at once, so
/// that cutting it short, or quitting in the middle, never costs her the reward: it is paid once, at the latest at the next start.
/// </summary>
public sealed class Owed
{
    /// <summary>Copper, find ids (finds.json), ingredient ids (cooking.json) and food ids (food.json).</summary>
    public sealed record Prize(int Copper = 0, string[]? Finds = null, string[]? Stock = null, string[]? Food = null)
    {
        public string[] Finds { get; init; } = Finds ?? Array.Empty<string>();
        public string[] Stock { get; init; } = Stock ?? Array.Empty<string>();
        public string[] Food { get; init; } = Food ?? Array.Empty<string>();
    }

    readonly string _path;
    readonly Dictionary<string, Prize> _prizes = new();

    public Owed(string path = "user://owed.json")
    {
        _path = path;
        if (path.Length == 0 || !FileAccess.FileExists(path)) return;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) return;
        foreach (var (k, v) in parsed.AsGodotDictionary())
        {
            var d = v.AsGodotDictionary();
            string[] Ids(string key) => d.ContainsKey(key) ? d[key].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();
            _prizes[k.AsString()] = new Prize(d.ContainsKey("copper") ? d["copper"].AsInt32() : 0, Ids("finds"), Ids("stock"), Ids("food"));
        }
    }

    public IReadOnlyCollection<string> Scenes => _prizes.Keys;
    public Prize? For(string scene) => _prizes.GetValueOrDefault(scene);

    public void Promise(string scene, Prize prize) { _prizes[scene] = prize; Save(); }
    public void Settle(string scene) { if (_prizes.Remove(scene)) Save(); }

    void Save()
    {
        if (_path.Length == 0) return;
        var all = new Godot.Collections.Dictionary();
        foreach (var (scene, p) in _prizes)
        {
            static Godot.Collections.Array Ids(string[] ids) => new(ids.Select(x => Variant.From(x)));
            all[scene] = new Godot.Collections.Dictionary { ["copper"] = p.Copper, ["finds"] = Ids(p.Finds), ["stock"] = Ids(p.Stock), ["food"] = Ids(p.Food) };
        }
        using var file = FileAccess.Open(_path, FileAccess.ModeFlags.Write);
        if (file == null) { GD.PushWarning($"Lily: cannot save {_path}"); return; }
        file.StoreString(Json.Stringify(all));
    }
}
