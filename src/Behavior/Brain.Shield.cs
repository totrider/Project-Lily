using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Shields: with a one-handed weapon or a wand she now and then (finds.json wield 'shield_chance') takes one of her shields along on the
/// other arm (BodyController.Shield.cs). In practice she shows a block or a bash first. In a spar the shield stops a pointer that rushes at
/// her, and between two attacks she shoves it at one close in front of her. The limits are the spar's (Brain.Melee.cs), and in practice those
/// of a stray cut (Brain.Stray.cs).
/// </summary>
public partial class Brain
{
    /// <summary>How often she takes a shield along when she could.</summary>
    public double ShieldChance { get => _shieldChance ?? Finds.ShieldChance; set => _shieldChance = value; }
    double? _shieldChance;
    /// <summary>The shield of the go going on or the last one with a shield, and what it did last: "block", "bash" or "".</summary>
    public Finds.Find? LastShield { get; private set; }
    public string LastShieldEvent { get; private set; } = "";
    /// <summary>How hard a pointer bounces off the shield, and how hard a bash sends it off (a share of a light blade's knock).</summary>
    public float BlockFlick { get; set; } = 1f;
    public float BashFlick { get; set; } = 1.4f;
    Finds.Find? _shieldForce;                 // debug: this one, whatever the dice

    Finds.Find? ShieldFor(string weapon)
    {
        if (!_body.TakesShield(weapon)) return null;
        if (_shieldForce != null) return _shieldForce;
        var mine = Finds.All.Where(f => _body.IsShield(f.Id) && Collection.Count(f.Id) > 0).ToList();
        return mine.Count == 0 || _rng.Randf() >= ShieldChance ? null : mine[_rng.RandiRange(0, mine.Count - 1)];
    }

    /// <summary>The same go with a shield on her other arm.</summary>
    BodyController.WieldPlan WithShield(BodyController.WieldPlan plan, Finds.Find? shield, bool spar, string move = "")
    {
        if (shield == null) return plan;
        LastShield = shield;
        LastShieldEvent = "";
        var show = move is "block" or "bash" ? new List<string> { move } : _rng.Randf() < 0.5f ? new List<string> { "block", "bash" } : new List<string> { _rng.Randf() < 0.5f ? "block" : "bash" };
        return plan with
        {
            Shield = shield.Id,
            ShieldShow = spar ? Array.Empty<string>() : show,
            Blocked = spar ? away => ShieldHit(shield, "block", away) : null,
            Bashed = way => { if (spar || StrayMayHit()) ShieldHit(shield, "bash", way, spar ? 1f : StrayFlick); },
        };
    }

    void ShieldHit(Finds.Find shield, string how, Vector2 way, float share = 1f)
    {
        if (share >= 1f && !_melee) return;
        LastShieldEvent = how;
        // like a rising cut: never up out of her reach, along the ground and at most a little up
        way = new Vector2(Math.Abs(way.X) < 0.25f ? (_body.FacingRight ? 0.8f : -0.8f) : way.X, Math.Min(way.Y, 0.15f)).Normalized();
        Flick(way, (how == "bash" ? BashFlick : BlockFlick) * MeleeFlick * share);
        if (how == "bash")
        {
            DropCoins();
            if (share >= 1f) { _meleeLanded++; MeleeHits++; LastMeleeEvent = "hit"; } else StrayHits++;
        }
        var line = Finds.HitLine(shield, how, _rng.Randf);
        if (line.Length > 0) SayAfter(line, 2);
        Face("poke_hit");
    }

    /// <summary>Debug: the shield meant by <paramref name="what"/> (its id, or "shield" for a random one), or null; and a weapon to go with it.</summary>
    Finds.Find? DebugShield(string what)
    {
        if (_body.IsShield(what)) return Finds.ById(what);
        if (what != "shield") return null;
        var all = Finds.All.Where(f => _body.IsShield(f.Id)).ToList();
        return all.Count == 0 ? null : all[_rng.RandiRange(0, all.Count - 1)];
    }

    string ShieldPartner(bool blade)
    {
        var pool = Finds.All.Where(f => f.Made && _body.TakesShield(f.Id) && (!blade || _body.WieldClass(f.Id) == "one") && BodySprite.FindPicture(f.Id) != null).ToList();
        var mine = pool.Where(f => Collection.Count(f.Id) > 0).ToList();
        if (mine.Count > 0) pool = mine;
        return pool.Count == 0 ? "" : pool[_rng.RandiRange(0, pool.Count - 1)].Id;
    }
}
