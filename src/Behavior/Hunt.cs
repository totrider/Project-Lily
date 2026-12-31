using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>Her hunting trap: what comes to which bait, how it behaves and what it leaves (assets/data/hunt.json, which explains the numbers).</summary>
public sealed class HuntData
{
    public const string Path = "res://assets/data/hunt.json";
    /// <summary>The find she needs (finds.json).</summary>
    public const string Trap = "hunting_trap";

    public sealed record Drop(string[] Of, (int Min, int Max) Count, double Chance);
    /// <summary>A kind of shadow: its look and ways are its size's, and so are its drops.</summary>
    public sealed record Shadow(string Id, string Name, double Weight, IReadOnlyDictionary<string, double> Likes, float Speed, float Step, float Hop,
        (int Min, int Max) Stops, (double Min, double Max) Pause, double Sniff, float Jolt, (double Min, double Max) Fight, bool Heavy, bool LooksBack,
        double Steals, double Ride, IReadOnlyList<Drop> Drops, (int Min, int Max) Copper, string[] Swag, string[] Say);

    public readonly List<Shadow> Shadows = new();
    public readonly Dictionary<string, string[]> Bait = new();
    public readonly Dictionary<string, string[]> Lines = new();
    public double Chance = 0.05, Cooldown = 1500, Boot = 0.07;
    public (double Min, double Max) Wait = (7, 16);
    public int Spare = 2, HelpFor = 3;

    public Shadow? ById(string id) => Shadows.FirstOrDefault(s => s.Id == id);
    /// <summary>What kind of bait a thing of the larder is; "" = none.</summary>
    public string KindOf(string ingredient) => Bait.FirstOrDefault(b => b.Value.Contains(ingredient)).Key ?? "";

    public static HuntData Load(string path = Path)
    {
        var data = new HuntData();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return data; }
        var d = parsed.AsGodotDictionary();
        static double Num(Godot.Collections.Dictionary from, string key, double fallback) => from.ContainsKey(key) ? from[key].AsDouble() : fallback;
        static string[] Strings(Godot.Collections.Dictionary from, string key) => from.ContainsKey(key) ? from[key].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();
        static (double, double) Range(Godot.Collections.Dictionary from, string key, double a, double b) =>
            from.ContainsKey(key) && from[key].AsGodotArray() is { Count: 2 } r ? (r[0].AsDouble(), r[1].AsDouble()) : (a, b);
        static (int, int) Whole(Godot.Collections.Dictionary from, string key, int a, int b) { var (x, y) = Range(from, key, a, b); return ((int)x, (int)y); }
        var hunt = d["hunt"].AsGodotDictionary();
        data.Chance = Num(hunt, "chance", data.Chance);
        data.Cooldown = Num(hunt, "cooldown", data.Cooldown);
        data.Boot = Num(hunt, "boot", data.Boot);
        data.Wait = Range(hunt, "wait", 7, 16);
        data.Spare = (int)Num(hunt, "spare", data.Spare);
        data.HelpFor = (int)Num(hunt, "help_for", data.HelpFor);
        var bait = d["bait"].AsGodotDictionary();
        foreach (var k in bait.Keys) data.Bait[k.AsString()] = Strings(bait, k.AsString());
        var say = d["say"].AsGodotDictionary();
        foreach (var k in say.Keys) data.Lines[k.AsString()] = Strings(say, k.AsString());
        foreach (var v in d["shadows"].AsGodotArray())
        {
            var s = v.AsGodotDictionary();
            data.Shadows.Add(new Shadow(s["id"].AsString(), s["name"].AsString(), Num(s, "weight", 1),
                s["likes"].AsGodotDictionary().ToDictionary(x => x.Key.AsString(), x => x.Value.AsDouble()),
                (float)Num(s, "speed", 40), (float)Num(s, "step", 8), (float)Num(s, "hop", 0), Whole(s, "stops", 1, 2), Range(s, "pause", 0.5, 1),
                Num(s, "sniff", 1), (float)Num(s, "jolt", 1), Range(s, "fight", 4, 7), s.ContainsKey("heavy") && s["heavy"].AsBool(),
                s.ContainsKey("looks_back") && s["looks_back"].AsBool(), Num(s, "steals", 0), Num(s, "ride", 0),
                s["drops"].AsGodotArray().Select(x => x.AsGodotDictionary()).Select(x => new Drop(Strings(x, "of"), Whole(x, "count", 1, 1), Num(x, "chance", 1))).ToList(),
                Whole(s, "copper", 0, 0), Strings(s, "swag"), Strings(s, "say")));
        }
        return data;
    }
}
