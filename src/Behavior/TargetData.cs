using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>Target practice as data (assets/data/target.json, which explains every number).</summary>
public sealed class TargetData
{
    public const string Path = "res://assets/data/target.json";

    public double Chance = 0.04, Cooldown = 600;
    public (int Min, int Max) Shots = (3, 6), Distance = (270, 430);
    /// <summary>How widely her arrows scatter at the lowest and at the highest combat level.</summary>
    public (double First, double Last) Spread = (0.75, 0.22);
    /// <summary>Copper per ring, from the bare rope rim (0) to the gold (5), and on top when every arrow scored.</summary>
    public int[] Pays = { 0, 1, 2, 3, 5, 8 };
    public int AllHit = 10;
    public double CoinArrow = 4;
    public Dictionary<string, double> Arrows = new() { ["plain"] = 1 };
    public Dictionary<string, string[]> Lines = new();

    public static TargetData Load(string path = Path)
    {
        var data = new TargetData();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return data; }
        var d = parsed.AsGodotDictionary();
        (double, double) Pair(string key) { var a = d[key].AsGodotArray(); return (a[0].AsDouble(), a[1].AsDouble()); }
        (int, int) Whole(string key) { var (a, b) = Pair(key); return ((int)a, (int)b); }
        data.Chance = d["chance"].AsDouble();
        data.Cooldown = d["cooldown"].AsDouble();
        data.Shots = Whole("shots");
        data.Distance = Whole("distance");
        data.Spread = Pair("spread");
        data.Pays = d["pays"].AsGodotArray().Select(x => x.AsInt32()).ToArray();
        data.AllHit = d["all_hit"].AsInt32();
        data.CoinArrow = d["coin_arrow"].AsDouble();
        data.Arrows = d["arrows"].AsGodotDictionary().ToDictionary(x => x.Key.AsString(), x => x.Value.AsDouble());
        data.Lines = d["say"].AsGodotDictionary().ToDictionary(x => x.Key.AsString(), x => x.Value.AsGodotArray().Select(l => l.AsString()).ToArray());
        return data;
    }

    /// <summary>The scatter at a level.</summary>
    public double SpreadAt(int level, int top) => Spread.First + (Spread.Last - Spread.First) * Math.Clamp((level - 1.0) / Math.Max(1, top - 1), 0, 1);

    /// <summary>The ring at <paramref name="r"/> from the middle (1 = the edge of the paint): 5 = gold, 4 red, 3 blue, 2 black, 1 white, 0 = the
    /// rope rim, -1 = a miss.</summary>
    public static int RingAt(double r) => r < 1 ? 5 - (int)(r * 5) : r <= Body.TargetWindow.Rim ? 0 : -1;
}
