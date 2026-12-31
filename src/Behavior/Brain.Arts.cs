using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The arts of the three stages of the sword of light (assets/data/arts.json): in a spar she picks one by what the pointer is doing and it changes her
/// next attack (<see cref="Duel"/>); in practice at most one shows, before her last move. The same limits as spar and practice hold.
/// </summary>
public partial class Brain
{
    SwordArts? _arts;
    readonly Dictionary<string, string> _artMoves = new();
    float _artChance, _artRepel = 1.6f;
    double _artPause = 0.45;
    string _onlyArt = "";                     // debug: the art of the next go

    /// <summary>The arts and their numbers.</summary>
    public SwordArts Arts => _arts ??= LoadArts();
    /// <summary>How often an art has thrown the pointer back.</summary>
    public int ArtRepelled { get; private set; }

    SwordArts LoadArts()
    {
        var arts = new SwordArts();
        var all = Json.ParseString(FileAccess.GetFileAsString("res://assets/data/arts.json"));
        if (all.VariantType != Variant.Type.Dictionary) { GD.PushWarning("Lily: cannot read arts.json"); return arts; }
        var d = all.AsGodotDictionary();
        static float F(Godot.Collections.Dictionary from, string key, float otherwise) => from.ContainsKey(key) ? (float)from[key].AsDouble() : otherwise;
        arts.Every = (int)F(d, "every", arts.Every);
        foreach (var (id, v) in d["arts"].AsGodotDictionary())
        {
            var a = v.AsGodotDictionary();
            arts.All[id.AsString()] = new SwordArts.Art(id.AsString(), F(a, "charge", 0.3f), (int)F(a, "attacks", 1), F(a, "knock", 1), F(a, "reach", 1), F(a, "near", 1), F(a, "quick", 1), F(a, "leap", 1));
        }
        var when = d["when"].AsGodotDictionary();
        arts.StillSpeed = F(when, "still_speed", arts.StillSpeed);
        arts.StillSeconds = F(when, "still_seconds", arts.StillSeconds);
        arts.SpeedMisses = (int)F(when, "speed_misses", arts.SpeedMisses);
        arts.SpeedPointer = F(when, "speed_pointer", arts.SpeedPointer);
        arts.EnchantMisses = (int)F(when, "enchant_misses", arts.EnchantMisses);
        arts.JumpAbove = F(when, "jump_above", arts.JumpAbove);
        arts.CycloneNear = F(when, "cyclone_near", arts.CycloneNear);
        arts.CycloneTurns = (int)F(when, "cyclone_turns", arts.CycloneTurns);
        arts.ShieldSpeed = F(when, "shield_speed", arts.ShieldSpeed);
        arts.ShieldNear = F(when, "shield_near", arts.ShieldNear);
        _artRepel = F(when, "shield_flick", _artRepel);
        var practice = d["practice"].AsGodotDictionary();
        _artChance = F(practice, "chance", 0.7f);
        _artPause = F(practice, "pause", 0.45f);
        foreach (var (move, art) in practice["moves"].AsGodotDictionary()) _artMoves[move.AsString()] = art.AsString();
        return arts;
    }

    /// <summary>The art whose sign lights up before the last of these moves (null = none this time).</summary>
    string? PracticeArt(IReadOnlyList<string> moves)
    {
        _ = Arts;
        var forced = _onlyArt;
        _onlyArt = "";
        if (forced != "") return forced;
        return moves.Count > 0 && _rng.Randf() < _artChance && _artMoves.TryGetValue(moves[^1], out var art) ? art : null;
    }

    /// <summary>A pointer that rushed at her bounces off the light.</summary>
    void ArtRepels(Vector2 way)
    {
        if (!_melee) return;
        ArtRepelled++;
        way = new Vector2(Mathf.Abs(way.X) < 0.25f ? (_body.FacingRight ? 0.8f : -0.8f) : way.X, Mathf.Min(way.Y, 0.15f)).Normalized();
        Flick(way, _artRepel * MeleeFlick);
    }

    /// <summary>Debug: one of the three swords of light, at random (lent if she has not made it), with one art ("" = she picks): at the pointer, or just shown.</summary>
    public string DebugArt(string art = "", bool spar = true)
    {
        var swords = Finds.All.Where(f => _body.WieldFolds(f.Id)).ToList();
        if (swords.Count == 0) return "there is no sword of light with arts";
        var sword = swords[_rng.RandiRange(0, swords.Count - 1)].Id;
        _onlyArt = art;
        var said = spar ? DebugMelee(sword) : DebugWield(sword, _artMoves.FirstOrDefault(m => m.Value == art).Key ?? "");
        if (spar ? !_melee : !_body.Wielding) _onlyArt = "";              // (she could not: not left over for another time)
        return said;
    }
}
