using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>The food there is and its numbers (assets/data/food.json, which explains them).</summary>
public sealed class FoodData
{
    public const string Path = "res://assets/data/food.json";

    public sealed record Food(string Id, string Name, string Size, double Weight, double Gull, double Energy, string About);

    public readonly List<Food> All = new();
    public readonly Dictionary<string, string[]> Lines = new();
    public double DiveChance = 0.03, DiveCooldown = 900, DiveEmpty = 0.2;
    public double GullPatience = 1.8;
    public string GullBonus = "grey_feather";
    public double SnackRested = 0.05, SnackWornOut = 0.5, SnackAfterMin = 2, SnackAfterMax = 6;

    public Food? ById(string id) => All.FirstOrDefault(f => f.Id == id);

    public static FoodData Load(string path = Path)
    {
        var data = new FoodData();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return data; }
        var d = parsed.AsGodotDictionary();
        double Num(Godot.Collections.Dictionary from, string key, double fallback) => from.ContainsKey(key) ? from[key].AsDouble() : fallback;
        Godot.Collections.Dictionary Part(string key) => d.ContainsKey(key) ? d[key].AsGodotDictionary() : new Godot.Collections.Dictionary();
        var dive = Part("dive");
        data.DiveChance = Num(dive, "chance", data.DiveChance);
        data.DiveCooldown = Num(dive, "cooldown", data.DiveCooldown);
        data.DiveEmpty = Num(dive, "empty", data.DiveEmpty);
        var gull = Part("gull");
        var gullChance = Num(gull, "chance", 0.25);
        data.GullPatience = Num(gull, "patience", data.GullPatience);
        if (gull.ContainsKey("bonus")) data.GullBonus = gull["bonus"].AsString();
        var snack = Part("snack");
        data.SnackRested = Num(snack, "rested", data.SnackRested);
        data.SnackWornOut = Num(snack, "worn_out", data.SnackWornOut);
        if (snack.ContainsKey("after"))
        {
            var after = snack["after"].AsGodotArray();
            (data.SnackAfterMin, data.SnackAfterMax) = (after[0].AsDouble(), after[1].AsDouble());
        }
        var sizes = Part("sizes");
        foreach (var v in d.ContainsKey("foods") ? d["foods"].AsGodotArray() : new Godot.Collections.Array())
        {
            var f = v.AsGodotDictionary();
            var size = f["size"].AsString();
            data.All.Add(new Food(f["id"].AsString(), f["name"].AsString(), size, Num(f, "weight", 1), Num(f, "gull", gullChance),
                Num(sizes, size, 0.3), f.ContainsKey("about") ? f["about"].AsString() : ""));
        }
        foreach (var (k, v) in Part("say")) data.Lines[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        return data;
    }
}

/// <summary>Her stash of food and how much she has eaten of each, saved in her user data folder. Kept apart from her finds:
/// the magpie never takes food, and the gull never takes finds.</summary>
public sealed class Pantry
{
    readonly string _path;
    readonly Dictionary<string, int> _stash = new(), _eaten = new();

    public Pantry(string path = "user://pantry.json")
    {
        _path = path;
        if (!FileAccess.FileExists(path)) return;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) return;
        var d = parsed.AsGodotDictionary();
        foreach (var (key, into) in new[] { ("stash", _stash), ("eaten", _eaten) })
            if (d.ContainsKey(key))
                foreach (var (k, v) in d[key].AsGodotDictionary()) into[k.AsString()] = (int)v.AsDouble();
    }

    public int Count(string id) => _stash.GetValueOrDefault(id);
    public int Eaten(string id) => _eaten.GetValueOrDefault(id);
    public int Total => _stash.Values.Sum();

    public void Add(string id) { _stash[id] = Count(id) + 1; Save(); }

    /// <summary>One of them is eaten; false if she has none.</summary>
    public bool Eat(string id)
    {
        if (Count(id) <= 0) return false;
        _stash[id]--;
        _eaten[id] = Eaten(id) + 1;
        Save();
        return true;
    }

    /// <summary>Empties it and deletes the file.</summary>
    public void Clear()
    {
        _stash.Clear();
        _eaten.Clear();
        if (FileAccess.FileExists(_path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(_path));
    }

    void Save()
    {
        Godot.Collections.Dictionary Of(Dictionary<string, int> counts)
        {
            var d = new Godot.Collections.Dictionary();
            foreach (var (k, v) in counts.Where(c => c.Value > 0).OrderBy(c => c.Key)) d[k] = v;
            return d;
        }
        using var f = FileAccess.Open(_path, FileAccess.ModeFlags.Write);
        f?.StoreString(Json.Stringify(new Godot.Collections.Dictionary { ["stash"] = Of(_stash), ["eaten"] = Of(_eaten) }, "  "));
    }
}
