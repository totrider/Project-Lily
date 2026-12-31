using System;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The pointer in the way while she practises (Brain.Wield.cs): a fast cut that really crosses it, or a foam dart that flies into
/// it, knocks it away, more gently than a spar (Brain.Melee.cs) and with a surprised line. She never turns, walks or aims for it.
/// The same limits as a spar: signed contract, Cheeky or Gremlin, never in streamer mode or with a fullscreen window in front.
/// </summary>
public partial class Brain
{
    /// <summary>How close (px) a practising blade or dart must come to the pointer: much closer than in a spar, it is an accident.</summary>
    public float StrayRadius { get; set; } = 14f;
    /// <summary>The knock, as a share of a spar's.</summary>
    public float StrayFlick { get; set; } = 0.5f;
    /// <summary>How often a practice has caught the pointer, and what she said the last time.</summary>
    public int StrayHits { get; private set; }
    public string LastStrayLine { get; private set; } = "";
    int _straySwingNo = -1;

    bool StrayMayHit() => Active != null && Pesters && !StreamerOn && !_busy && !_melee && !CordOut && !PointerStuck && !PointerGrabbed
        && !_sensor.IsFullscreen(_sensor.GetForeground());

    /// <summary>Where a practice dart finds the pointer: nowhere while she may not touch it.</summary>
    Vector2 StrayTarget()
    {
        if (!StrayMayHit()) return new Vector2(-1e7f, -1e7f);
        var p = _body.Pointer();
        return new Vector2(p.X, p.Y);
    }

    /// <summary>The practising blade has moved: once per attack, a pointer it passed through is knocked along the cut.</summary>
    void StraySweep(Finds.Find weapon, WeaponWindow.Blade now, WeaponWindow.Blade before)
    {
        if (_straySwingNo == _body.WieldSwingNo || !StrayMayHit()) return;
        var p = _body.Pointer();
        var pointer = new Vector2(p.X, p.Y);
        var touched = false;
        for (var i = 0; i <= 4 && !touched; i++)                         // the fast swing is a few frames' jump: look in between as well
        {
            var near = Geometry2D.GetClosestPointToSegment(pointer, before.Fist.Lerp(now.Fist, i / 4f), before.Tip.Lerp(now.Tip, i / 4f));
            touched = near.DistanceTo(pointer) <= StrayRadius * BodySprite.UiFactor;
        }
        if (!touched) return;
        var along = now.Tip - before.Tip;
        var ahead = new Vector2(_body.FacingRight ? 1 : -1, 0);
        Flick(along.LengthSquared() > 1f ? along.Normalized() : ahead, (MeleeFlick + MeleeFlickWeight * _body.WieldWeight(weapon.Id)) * StrayFlick);
        Strayed(weapon);
    }

    void StrayDart(Finds.Find weapon, Vector2 dir)
    {
        if (!StrayMayHit()) return;
        if (SpellHit(dir, StrayFlick)) { Strayed(weapon); return; }
        Flick(dir, (MeleeFlick * 0.6f + MeleeFlickWeight * _body.WieldWeight(weapon.Id)) * StrayFlick);
        Strayed(weapon);
    }

    /// <summary>How near (px) a sound wave or a gust must pass the pointer: they are broad.</summary>
    public float KnockRadius { get; set; } = 36f;
    /// <summary>How likely she is to nod off after playing the sleepy flute.</summary>
    public float FluteNapChance { get; set; } = 0.5f;
    Tween? _shake;

    /// <summary>A war horn's blast shakes the pointer where it is; a gust from the baton blows it along.</summary>
    void InstrumentHit(Finds.Find weapon, Vector2 dir)
    {
        if (!StrayMayHit()) return;
        if (weapon.Id == "w_war_horn") Shake();
        else Flick(dir, MeleeFlick * StrayFlick);
        Strayed(weapon);
    }

    void Shake()
    {
        var p = _body.Pointer();
        var from = new Vector2(p.X, p.Y);
        _shake?.Kill();
        _shake = CreateTween();
        _shake.TweenMethod(Callable.From<float>(t =>
        {
            var reach = 22f * BodySprite.UiFactor * (1f - t);
            var at = from + new Vector2(Mathf.Sin(t * 50f), Mathf.Cos(t * 37f)) * reach;
            _sensor.MoveCursor((int)at.X, (int)at.Y);
        }), 0f, 1f, 0.6);
    }

    void Strayed(Finds.Find weapon)
    {
        StrayHits++;
        DropCoins();
        if (_straySwingNo == _body.WieldSwingNo) return;                 // (a burst: one line)
        _straySwingNo = _body.WieldSwingNo;
        var line = Finds.StrayLine(weapon, _body.WieldClass(weapon.Id) ?? "one", _rng.Randf);
        if (line.Length > 0) { LastStrayLine = line; SayAfter(line, 2); }
        Face("practice_stray");
    }
}
