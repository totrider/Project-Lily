using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>Sparkles an arrow sheds in flight or throws out where it hits: their colours (pale to deep), their shape and how many.</summary>
public sealed class ArrowFx
{
    public Color[] Tones = { Colors.White };
    /// <summary>"star", "heart", "flake" or "dot".</summary>
    public string Shape = "star";
    /// <summary>Trail: one sparkle per this many pixels flown. Burst: how many are thrown out.</summary>
    public float Every = 16f;
    public int Count = 18;
    /// <summary>Burst: a ring of dashes widens around the hit.</summary>
    public bool Ring;
}

/// <summary>
/// One kind of arrow, from assets/data/arrows.json. Its picture is the bow rig's arrow of the same id (drawn by the art pipeline);
/// everything else about it is here: how it flies, what a hit does, what it sheds, who shoots it and how often.
/// </summary>
public sealed class ArrowKind
{
    public string Id = "plain";
    /// <summary>What the debug window calls it.</summary>
    public string Name = "";
    /// <summary>"split" (one arrow that comes apart into three, fanning out), "boomerang" (goes past the pointer and comes round again,
    /// at the pointer or at her), "aimed" (flies where she aimed, steers a little, can miss), "homing" (follows the pointer, never misses),
    /// "bounce" (straight, off the screen's edges <see cref="Bounces"/> times), "corkscrew" (straight, weaving <see cref="Wobble"/> px to the sides),
    /// "sucker" (aimed, on a cord: it sticks to the pointer and she reels it in),
    /// "note" (it sticks in the screen beside the pointer with a slip of paper to read).</summary>
    public string Flight = "aimed";
    public float Speed = 1f;
    public int Bounces;
    public float Wobble;
    /// <summary>"split": how far apart the three fly (degrees between neighbours). "boomerang": how often it comes back at her instead of the pointer.</summary>
    public float Fan = 13f;
    public double SelfChance;
    /// <summary>A hit knocks the pointer away, this many times the usual distance (0 = it does not move the pointer).</summary>
    public float Flick = 1f;
    /// <summary>After a hit the sparkles stay on the pointer for this many seconds and follow it.</summary>
    public float Linger;
    /// <summary>A miss does not stick in the edge of the monitors: it goes off there, with its burst (and <see cref="MoreBursts"/>).</summary>
    public bool Pops;
    /// <summary>A hit always knocks this much Drack (copper, least and most) off the pointer, instead of the usual few coins by chance.</summary>
    public (int Least, int Most)? Coins;
    /// <summary>May be one of several arrows shot in a row.</summary>
    public bool Volley;
    public ArrowFx? Trail, Burst;
    /// <summary>How likely it is, per mischief choice ("cheeky", "gremlin", "angelic"). The plain arrow's numbers only say who shoots at all.</summary>
    public Dictionary<string, double> Weights = new();
    /// <summary>What she says as she lets it fly, and when it hits (empty = her usual lines).</summary>
    public string[] Lines = Array.Empty<string>(), HitLines = Array.Empty<string>(), MissLines = Array.Empty<string>();
    /// <summary>What she says when her own arrow hits her.</summary>
    public string[] SelfLines = Array.Empty<string>();
    /// <summary>A hit drops the pointer through a hole: it comes out about this many px away (<see cref="BurstOut"/> = the sparkles there).</summary>
    public float Teleport;
    public ArrowFx? BurstOut;
    /// <summary>Further bursts near the hit, one after the other (the firework).</summary>
    public ArrowFx[] MoreBursts = Array.Empty<ArrowFx>();
    /// <summary>"note": what the slip of paper may say (the second list is angelic's), and how long it can be read.</summary>
    public string[] Notes = Array.Empty<string>(), NotesAngelic = Array.Empty<string>();
    public float NoteSeconds = 6f;
    /// <summary>A hit glues the pointer to the spot for this many seconds (a click or Escape frees it at once).</summary>
    public float Stick;
    /// <summary>"sucker": how fast she reels the pointer in (px/s), and how far the user has to pull it away from her, in a short time, to pop it off.</summary>
    public float Reel = 320f, PullFree = 240f;
    /// <summary>"sucker": what she says when she has reeled the pointer in, and when it came off.</summary>
    public string[] WonLines = Array.Empty<string>(), LostLines = Array.Empty<string>();

    /// <summary>Not an arrow of its own: each time, one of the gems she has dug up and kept is its tip (picture gem_&lt;find id&gt;),
    /// and the rarer the stone, the more the arrow does. Without a gem she shoots the plain arrow instead.</summary>
    public bool Gems;
    /// <summary>A hit with a gem pays this share (percent) of what the shop asks for such a gem; null = nothing extra.</summary>
    public (int Least, int Most)? GemPay;

    public double Weight(string mischief) => Weights.GetValueOrDefault(mischief);
    public ArrowKind Clone() => (ArrowKind)MemberwiseClone();
}

/// <summary>The kinds of arrow she has and the dice that pick one.</summary>
public sealed class ArrowKinds
{
    public const string Path = "res://assets/data/arrows.json";

    readonly List<ArrowKind> _kinds = new();

    public IReadOnlyList<ArrowKind> All => _kinds;
    public ArrowKind Plain { get; private set; } = new() { Volley = true, Weights = { ["cheeky"] = 1, ["gremlin"] = 1 } };

    public ArrowKind? Get(string? id) => id == null ? null : _kinds.FirstOrDefault(k => k.Id == id);

    public static ArrowKinds Load(string path = Path)
    {
        var all = new ArrowKinds();
        if (FileAccess.FileExists(path) && Json.ParseString(FileAccess.GetFileAsString(path)).AsGodotDictionary() is { } d && d.ContainsKey("arrows"))
        {
            foreach (var v in d["arrows"].AsGodotArray())
            {
                var e = v.AsGodotDictionary();
                string S(string k, string or) => e.ContainsKey(k) ? e[k].AsString() : or;
                float F(string k, float or) => e.ContainsKey(k) ? (float)e[k].AsDouble() : or;
                string[] L(string k) => e.ContainsKey(k) ? e[k].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();
                var kind = new ArrowKind
                {
                    Id = S("id", "plain"), Flight = S("flight", "aimed"), Speed = F("speed", 1f), Bounces = (int)F("bounces", 0), Wobble = F("wobble", 0),
                    Flick = F("flick", 1f), Linger = F("linger", 0), Volley = e.ContainsKey("volley") && e["volley"].AsBool(),
                    Trail = Fx(e, "trail"), Burst = Fx(e, "burst"), Lines = L("say"), HitLines = L("hit_say"), MissLines = L("miss_say"), SelfLines = L("self_say"),
                    Fan = F("fan", 13f), SelfChance = F("self_chance", 0f),
                    Teleport = F("teleport", 0f), BurstOut = Fx(e, "burst_out"), Notes = L("notes"), NotesAngelic = L("notes_angelic"), NoteSeconds = F("note_seconds", 6f),
                    MoreBursts = e.ContainsKey("more_bursts") ? e["more_bursts"].AsGodotArray().Select(x => FxOf(x.AsGodotDictionary())).OfType<ArrowFx>().ToArray() : Array.Empty<ArrowFx>(),
                    Pops = e.ContainsKey("pops") && e["pops"].AsBool(),
                    Coins = e.ContainsKey("coins") && e["coins"].AsGodotArray() is { Count: 2 } coins ? (coins[0].AsInt32(), coins[1].AsInt32()) : null,
                    GemPay = e.ContainsKey("gem_pay") && e["gem_pay"].AsGodotArray() is { Count: 2 } share ? (share[0].AsInt32(), share[1].AsInt32()) : null,
                    Gems = e.ContainsKey("gems") && e["gems"].AsBool(),
                    Stick = F("stick", 0f), Reel = F("reel", 320f), PullFree = F("pull_free", 240f), WonLines = L("won_say"), LostLines = L("lost_say"),
                };
                kind.Name = S("name", kind.Id);
                if (e.ContainsKey("weight"))
                    foreach (var (m, w) in e["weight"].AsGodotDictionary()) kind.Weights[m.AsString()] = w.AsDouble();
                all._kinds.Add(kind);
            }
        }
        if (all.Get("plain") is { } plain) all.Plain = plain; else all._kinds.Insert(0, all.Plain);
        return all;
    }

    static ArrowFx? Fx(Godot.Collections.Dictionary e, string key)
    {
        return e.ContainsKey(key) ? FxOf(e[key].AsGodotDictionary()) : null;
    }

    static ArrowFx? FxOf(Godot.Collections.Dictionary f)
    {
        var fx = new ArrowFx();
        if (f.ContainsKey("tones")) fx.Tones = f["tones"].AsGodotArray().Select(x => new Color(x.AsString())).ToArray();
        if (f.ContainsKey("shape")) fx.Shape = f["shape"].AsString();
        if (f.ContainsKey("every")) fx.Every = (float)f["every"].AsDouble();
        if (f.ContainsKey("count")) fx.Count = (int)f["count"].AsDouble();
        if (f.ContainsKey("ring")) fx.Ring = f["ring"].AsBool();
        return fx.Tones.Length == 0 ? null : fx;
    }

    /// <summary>True if someone with this mischief choice shoots at all (with the special arrows switched off, only if the plain arrow is theirs).</summary>
    public bool AnyFor(string mischief, double specialChance) =>
        Plain.Weight(mischief) > 0 || specialChance > 0 && _kinds.Any(k => k != Plain && k.Weight(mischief) > 0);

    /// <summary>
    /// The arrow for the next shot: mostly the plain one, with <paramref name="specialChance"/> one of the others, by their weights.
    /// Someone who has no plain arrow (angelic) always gets one of theirs. Null: this mischief choice does not shoot.
    /// </summary>
    public ArrowKind? Pick(string mischief, double specialChance, RandomNumberGenerator rng, Func<ArrowKind, double>? favour = null)
    {
        double Weight(ArrowKind k) => k.Weight(mischief) * (favour?.Invoke(k) ?? 1);
        var plainOk = Plain.Weight(mischief) > 0;
        if (specialChance <= 0 || plainOk && rng.Randf() >= specialChance) return plainOk ? Plain : null;
        var special = _kinds.Where(k => k != Plain && k.Weight(mischief) > 0).ToList();
        if (special.Count == 0) return plainOk ? Plain : null;
        var roll = rng.Randf() * special.Sum(Weight);
        foreach (var k in special)
        {
            roll -= Weight(k);
            if (roll <= 0) return k;
        }
        return special[^1];
    }
}
