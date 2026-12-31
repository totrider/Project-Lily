using System;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// What the special wands' spells do to the pointer they hit (WandSpells says which does what; assets/data/wands.json), and what she says when the
/// mended one misfires. The vine holds the pointer the way the honey arrow does: a click or Escape frees it at once.
/// </summary>
public partial class Brain
{
    /// <summary>What the last special spell did to the pointer (push, up, hold, shiver, hop, chase), for the self-test and the debug window.</summary>
    public string LastSpellHit { get; private set; } = "";
    public string LastMisfireLine { get; private set; } = "";
    bool _vines;
    static readonly ArrowFx _ta = new() { Tones = new[] { new Color("e03c40"), new Color("d8b8ff"), new Color("f0c040") }, Count = 14, Ring = true };      // where the pointer turns up again

    void InitWands() => _body.WandMisfired += OnWandMisfired;
    void ExitWands() => _body.WandMisfired -= OnWandMisfired;

    /// <summary>A shot has landed: true if it was a special wand's spell and has done its own thing. <paramref name="share"/> = how much of a spar's knock.</summary>
    bool SpellHit(Vector2 dir, float share)
    {
        if (_body.SpellLanding is not { } spell) return false;
        if (PointerStuck) return true;                                   // (the vine has it: the rest of the go does nothing)
        var knock = MeleeFlick * 0.4f * spell.Knock * share;
        LastSpellHit = spell.Hit;
        switch (spell.Hit)
        {
            case "up": Flick((dir + new Vector2(0, -1.6f)).Normalized(), knock); break;
            case "hold": HoldInVines(spell.Seconds * Mathf.Lerp(0.5f, 1f, Mathf.Clamp(share, 0f, 1f))); break;
            case "shiver": Shake(); break;
            case "chase": ChaseDot(spell.Seconds * Mathf.Lerp(0.5f, 1f, Mathf.Clamp(share, 0f, 1f))); break;
            case "hop": HopPointer(spell.Distance * BodySprite.UiFactor * Mathf.Lerp(0.5f, 1f, Mathf.Clamp(share, 0f, 1f)), _ta, dir); break;
            default: Flick(dir, knock); break;
        }
        return true;
    }

    void HoldInVines(float seconds)
    {
        var at = PointerNow();
        _flick?.Kill();
        _shake?.Kill();
        _sensor.SetCursorGrab(true);
        _vines = true;
        _stick = CreateTween();
        _stick.TweenMethod(Callable.From<float>(_ => _sensor.MoveCursor((int)at.X, (int)at.Y)), 0f, 1f, seconds);
        _stick.TweenCallback(Callable.From(() => EndStick("unstuck")));
    }

    /// <summary>How eagerly the pointer runs after the red dot (a share of the way each second, the higher the closer behind it).</summary>
    public float DotPull { get; set; } = 9f;

    // the laser pointer: the dot lands on the pointer and runs off, and the pointer cannot help itself. The user's own hand still counts, and a click
    // or Escape puts the dot out at once (as with the vine).
    void ChaseDot(float seconds)
    {
        _flick?.Kill();
        _shake?.Kill();
        _sensor.SetCursorGrab(true);
        _vines = true;
        var at = PointerNow();
        var (last, seen) = (0f, at);
        _stick = CreateTween();
        _stick.TweenMethod(Callable.From<float>(t =>
        {
            var dt = Math.Max(0f, t - last);
            last = t;
            at += PointerNow() - seen;                                  // (what the user moved it meanwhile)
            if (_body.DotAt is { } dot) at = at.Lerp(dot, 1f - Mathf.Exp(-DotPull * dt));
            _sensor.MoveCursor(Mathf.RoundToInt(at.X), Mathf.RoundToInt(at.Y));
            seen = PointerNow();
        }), 0f, seconds, seconds);
        _stick.TweenCallback(Callable.From(() => EndStick("unstuck")));
    }

    void OnWandMisfired(WandSpells.Misfire misfire)
    {
        if (misfire.Say.Length == 0 || _rng.Randf() >= WandSpells.SayChance) return;
        LastMisfireLine = misfire.Say[_rng.RandiRange(0, misfire.Say.Length - 1)];
        SayAfter(LastMisfireLine, 3);
    }

    /// <summary>Debug: the mended wand does this one thing until told otherwise ("" = its own dice again).</summary>
    public string DebugMisfire(string kind)
    {
        WandSpells.Always = kind.Length > 0 ? kind : null;
        return kind.Length > 0 ? $"from now on always '{kind}'. " + DebugWield(kind == "eats" ? "w_mint_wand" : "w_mended_wand") : "the wands follow their own dice again";
    }
}
