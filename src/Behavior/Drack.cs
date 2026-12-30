using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>Drack, her currency: the amounts (assets/data/drack.json) and her purse, saved in user://drack.json. All in copper.</summary>
public sealed class Drack
{
    public const string DataPath = "res://assets/data/drack.json";

    public double Scavenging { get; private set; }
    public int LevelPay { get; private set; }
    public float HitChance { get; set; }
    public double HitGap { get; set; }
    public (int Least, int Most) HitAmount { get; private set; }
    /// <summary>Coins in her blanket when she wakes by herself.</summary>
    public float NapChance { get; set; }
    public (int Least, int Most) NapAmount { get; private set; }
    /// <summary>Coins that shake loose from a pointer she has stolen: tried every so many seconds while she holds it.</summary>
    public float HoldChance { get; set; }
    public (float Least, float Most) HoldEvery { get; private set; }
    public (int Least, int Most) HoldAmount { get; private set; }
    public IReadOnlyDictionary<string, (int Least, int Most)> Finds => _finds;
    public IReadOnlyDictionary<string, (int Least, int Most)> Catch => _catch;
    public IReadOnlyDictionary<string, (int Least, int Most)> Acts => _acts;
    readonly Dictionary<string, (int, int)> _finds = new(), _catch = new(), _acts = new();

    readonly string _path;
    /// <summary>What she has, in copper.</summary>
    public long Purse { get; private set; }

    public Drack(string path = "user://drack.json")
    {
        _path = path;
        ReadData();
        if (!FileAccess.FileExists(path)) return;
        var saved = Json.ParseString(FileAccess.GetFileAsString(path));
        if (saved.VariantType == Variant.Type.Dictionary && saved.AsGodotDictionary().TryGetValue("purse", out var purse))
            Purse = Math.Max(0, (long)purse.AsDouble());
    }

    void ReadData()
    {
        if (!FileAccess.FileExists(DataPath)) return;
        var root = Json.ParseString(FileAccess.GetFileAsString(DataPath)).AsGodotDictionary();
        Scavenging = root["scavenging"].AsDouble();
        LevelPay = root["level"].AsInt32();
        var hit = root["hit"].AsGodotDictionary();
        HitChance = (float)hit["chance"].AsDouble();
        HitGap = hit["gap"].AsDouble();
        HitAmount = Range(hit["amount"]);
        var nap = root["nap"].AsGodotDictionary();
        NapChance = (float)nap["chance"].AsDouble();
        NapAmount = Range(nap["amount"]);
        var hold = root["hold"].AsGodotDictionary();
        HoldChance = (float)hold["chance"].AsDouble();
        var every = hold["every"].AsGodotArray();
        HoldEvery = ((float)every[0].AsDouble(), (float)every[1].AsDouble());
        HoldAmount = Range(hold["amount"]);
        foreach (var (table, into) in new[] { ("finds", _finds), ("catch", _catch), ("acts", _acts) })
            foreach (var (k, v) in root[table].AsGodotDictionary()) into[k.AsString()] = Range(v);
    }

    static (int, int) Range(Variant v)
    {
        var a = v.AsGodotArray();
        return (a[0].AsInt32(), a[1].AsInt32());
    }

    public void Add(long copper)
    {
        if (copper == 0) return;
        Purse = Math.Max(0, Purse + copper);
        Save();
    }

    /// <summary>Takes this much out; false (and nothing changes) if she has less.</summary>
    public bool Spend(long copper)
    {
        if (copper < 0 || copper > Purse) return false;
        Purse -= copper;
        Save();
        return true;
    }

    public void Empty()
    {
        Purse = 0;
        Save();
    }

    void Save()
    {
        using var f = FileAccess.Open(_path, FileAccess.ModeFlags.Write);
        f?.StoreString(Json.Stringify(new Godot.Collections.Dictionary { ["purse"] = Purse }, "  "));
    }

    public static (long Gold, int Silver, int Copper) Split(long copper) => (copper / 10000, (int)(copper / 100 % 100), (int)(copper % 100));

    /// <summary>"12g 34s 5c"; the empty coins are left out ("0c" for nothing).</summary>
    public static string Words(long copper)
    {
        var (g, s, c) = Split(copper);
        var parts = new[] { g > 0 ? $"{g}g" : "", s > 0 ? $"{s}s" : "", c > 0 || copper == 0 ? $"{c}c" : "" };
        return string.Join(" ", parts.Where(p => p.Length > 0));
    }
}
