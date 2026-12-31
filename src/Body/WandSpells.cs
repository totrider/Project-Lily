using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

/// <summary>
/// The special wands' spells (assets/data/wands.json, which explains every number): what flies, how fast, and what it does to the pointer.
/// The mended wand misfires: <see cref="Roll"/> says what comes out of it this time.
/// </summary>
public static class WandSpells
{
    const string Path = "res://assets/data/wands.json";

    /// <param name="Look">What flies (DartWindow.Wands.cs).</param>
    /// <param name="Hit">push, up, hold, shiver or hop (Brain.Wands.cs).</param>
    public sealed record Spell(string Weapon, string Look, float Speed, float Rest, bool Homes, string Hit, float Knock, float Seconds, float Distance, bool Misfires, float Eats);
    public sealed record Misfire(string Kind, float Weight, string[] Say);

    static readonly Dictionary<string, Spell> _spells = new();
    static readonly List<Misfire> _misfires = new();
    public static IReadOnlyDictionary<string, Spell> All => _spells;
    public static IReadOnlyList<Misfire> Misfires => _misfires;
    public static float SayChance { get; private set; }
    /// <summary>Set by the self-test and the debug window: the mended wand always does this ("own", "borrow", "back", "puff"); null = its own dice.</summary>
    public static string? Always { get; set; }

    static WandSpells()
    {
        if (!FileAccess.FileExists(Path) || Json.ParseString(FileAccess.GetFileAsString(Path)).Obj is not Godot.Collections.Dictionary d) return;
        foreach (var (id, value) in d["spells"].AsGodotDictionary())
        {
            var s = value.AsGodotDictionary();
            float F(string k, float other) => s.ContainsKey(k) ? s[k].AsSingle() : other;
            bool B(string k) => s.ContainsKey(k) && s[k].AsBool();
            _spells[id.AsString()] = new(id.AsString(), s["look"].AsString(), F("speed", 900f), F("rest", 0.7f), B("homes"), s["hit"].AsString(),
                F("knock", 1f), F("seconds", 1f), F("distance", 250f), B("misfires"), F("eats", 0f));
        }
        foreach (var (kind, value) in d["misfires"].AsGodotDictionary())
        {
            if (value.VariantType != Variant.Type.Dictionary) { SayChance = value.AsSingle(); continue; }
            var m = value.AsGodotDictionary();
            _misfires.Add(new(kind.AsString(), m["weight"].AsSingle(), m.ContainsKey("say") ? m["say"].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>()));
        }
    }

    public static Spell? Of(string weapon) => _spells.GetValueOrDefault(weapon);

    /// <summary>What a wand that misfires does this time.</summary>
    public static Misfire? Roll()
    {
        if (Always != null) return _misfires.FirstOrDefault(m => m.Kind == Always);
        var at = GD.Randf() * _misfires.Sum(m => m.Weight);
        foreach (var m in _misfires) if (m.Weight > 0f && (at -= m.Weight) <= 0f) return m;
        return _misfires.LastOrDefault();
    }

    /// <summary>Another special wand's spell, for the mended one to borrow.</summary>
    public static Spell Borrow()
    {
        var others = _spells.Values.Where(s => !s.Misfires).ToArray();
        return others[GD.RandRange(0, others.Length - 1)];
    }
}
