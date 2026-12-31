using System;
using System.Collections.Generic;
using System.Numerics;

namespace Lily.Body;

// The arts of a folding sword of light (SwordArts): what the pointer has been doing, which art that calls for, and how long it lasts.
public sealed partial class Duel
{
    /// <summary>The sword's arts (null = it has none), and the only one she may use (debug; "" = she picks by what the pointer does).</summary>
    public SwordArts? Arts { get; set; }
    public string OnlyArt { get; set; } = "";
    /// <summary>The art she is using (null = none), and how many she has used.</summary>
    public SwordArts.Art? Art { get; private set; }
    public int ArtsUsed { get; private set; }
    /// <summary>True for the frame an art begins, and for the one in which a pointer that rushed at her is thrown back.</summary>
    public bool ArtBegan { get; private set; }
    public bool Repelled { get; private set; }
    /// <summary>How many attacks in a row have found nothing.</summary>
    public int Misses { get; private set; }

    /// <summary>After a hit the pointer flies off by her doing, not by the user's: for this long its speed says nothing.</summary>
    const float DeafSeconds = 0.5f;
    /// <summary>An art that never gets its attack is over after this long.</summary>
    const float ArtLongest = 5f;
    Vector2 _pointer, _pointerV;
    bool _seen, _landed;
    float _still, _deafUntil, _charge, _artAt;
    int _artLeft, _artSwing = -99;
    readonly Queue<float> _turns = new();

    float Quick => Art?.Quick ?? 1f;
    float Leap => Art?.Leap ?? 1f;
    bool Uses(string art) => Art?.Id == art;

    /// <summary>Told by whoever tests the blade against the pointer: this attack has met it.</summary>
    public void Hit()
    {
        _landed = true;
        Misses = 0;
        Deaf();
        if (Uses("enchant")) _artLeft = 1;                               // (it was for the one hit)
    }

    // (how long it has rested stays as it was: being knocked away is not moving by itself)
    void Deaf() => (_deafUntil, _pointerV) = (Elapsed + DeafSeconds, Vector2.Zero);

    /// <summary>Every frame: how the pointer moves, and an art that is called for now.</summary>
    void WatchPointer(float dt, Vector2 pointer)
    {
        ArtBegan = Repelled = false;
        if (Arts == null) return;
        if (_seen && Elapsed >= _deafUntil)
        {
            _pointerV = Vector2.Lerp(_pointerV, (pointer - _pointer) / dt, 1f - MathF.Exp(-10f * dt));
            _still = _pointerV.Length() < Arts.StillSpeed ? _still + dt : 0f;
        }
        _pointer = pointer;
        _seen = true;
        _charge = Math.Max(0f, _charge - dt);
        while (_turns.Count > 0 && Elapsed - _turns.Peek() > 2f) _turns.Dequeue();
        if (Art != null)
        {
            if (_artLeft <= 0 && _charge <= 0f || Elapsed - _artAt > ArtLongest && Now == Phase.Ready) Art = null;
            return;
        }
        if (_toFloor || Swings >= _s.Attacks || Elapsed > _s.Seconds || Swings - _artSwing < Arts.Every || Now is not (Phase.Ready or Phase.Windup)) return;
        if (Called(pointer) is not { } id || !Arts.All.TryGetValue(id, out var art)) return;
        if (Now == Phase.Windup && id != "shield") return;                // (only a shield breaks off an attack)
        Art = art;
        ArtsUsed++;
        ArtBegan = true;
        _artAt = Elapsed;
        _artLeft = art.Attacks;
        _artSwing = Swings;
        _charge = art.Charge;
        if (id != "shield") { _stepCool = Math.Max(_stepCool, art.Charge); return; }      // (she stays down until the sign has shown)
        Repelled = true;
        Deaf();
        if (Now == Phase.Windup) Enter(Phase.Ready);
    }

    /// <summary>The art that suits what the pointer is doing, or null.</summary>
    string? Called(Vector2 pointer)
    {
        var a = Arts!;
        bool May(string art) => OnlyArt == "" || OnlyArt == art;
        var d = pointer - Shoulder;
        var dist = Math.Max(1f, d.Length());
        var bearing = MathF.Abs(MathF.Atan2(-d.Y, d.X * Dir) * Rad);
        if (May("shield") && dist < a.ShieldNear * R && -Vector2.Dot(_pointerV, d / dist) > a.ShieldSpeed) return "shield";
        if (OnlyArt is not ("" or "shield")) return Elapsed > 0.3f && (OnlyArt != "cyclone" || _s.CanSpin) ? OnlyArt : null;      // (debug: whatever the pointer does)
        if (OnlyArt == "shield") return null;
        if (Grounded && -d.Y > a.JumpAbove * R) return "jump";
        if (Swings == 0) return null;                                     // (the first attack is a plain one)
        if (_s.CanSpin && (bearing > 110f && dist < a.CycloneNear * R || _turns.Count >= a.CycloneTurns)) return "cyclone";
        if (Misses >= a.EnchantMisses) return "enchant";
        if (Misses >= a.SpeedMisses && _pointerV.Length() > a.SpeedPointer) return "speed";
        return _still >= a.StillSeconds && dist < 1.6f * R ? "buster" : null;
    }

    /// <summary>An attack is over: did it find the pointer, and does the art go on?</summary>
    void AttackOver()
    {
        Misses = _landed ? 0 : Misses + 1;
        _landed = false;
        if (Art != null && --_artLeft <= 0) Art = null;
    }
}
