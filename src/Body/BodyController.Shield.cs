using System;
using Godot;

namespace Lily.Body;

// A shield on her far arm, beside a one-handed weapon or a wand (BodyController.Wield). It is one more picture in the weapon's
// window, held by her far hand; how it is held is data (WieldRig.ShieldPoses). It does two things by itself while she stands
// ready: it goes up when the pointer rushes at her (a block), and in a fight, between two attacks, it is shoved at a pointer
// close in front of her (a bash). What either does to the pointer is the caller's (WieldPlan.Blocked / Bashed).
// Worked out only while she shows a pose with it (Wield's Show), so nothing runs otherwise.
public partial class BodyController
{
    /// <summary>How fast (px/s) the pointer must come at her, and how near (px), for the shield to go up; seconds between two blocks.</summary>
    public float BlockSpeed { get; set; } = 900f;
    public float BlockNear { get; set; } = 210f;
    public double BlockCooldown { get; set; } = 1.3;
    /// <summary>How near (px) in front of her the pointer must be for a bash, the seconds between two, and how near the shield must come to it.</summary>
    public float BashNear { get; set; } = 130f;
    public double BashCooldown { get; set; } = 2.6;
    public float BashReach { get; set; } = 75f;

    /// <summary>The shield on her arm now (a find id), or null; what it is doing ("" = nothing, "block", "bash").</summary>
    public string? ShieldHeld => _shield;
    public string ShieldMove { get; private set; } = "";
    /// <summary>How often it has stopped the pointer and how often a bash was made, ever (for the self-test).</summary>
    public int ShieldBlocks { get; private set; }
    public int ShieldBashes { get; private set; }
    /// <summary>How far (art px) she has stepped into a bash right now.</summary>
    public float ShieldShove { get; private set; }

    /// <summary>True for a shield, and for a weapon that leaves her far hand free for one.</summary>
    public bool IsShield(string find) => _sprite.Wielder?.Shields.ContainsKey(find) == true;
    public bool TakesShield(string weapon) => _sprite.Wielder is { } rig && rig.Weapons.TryGetValue(weapon, out var w) && w.TakesShield;

    const double BlockSeconds = 0.4, WindupSeconds = 0.13, BashSeconds = 0.36, BashLands = 0.2;
    string? _shield;
    Vector2 _shieldAt, _shieldPointer, _shieldPointerV;
    float _shieldTilt;
    double _shieldClock, _shieldLast, _shieldMoveAt, _nextBlock, _nextBash;       // (the clock runs at WieldSpeed)
    bool _bashLanded;

    /// <summary>How far (desktop px) this practice's shield reaches from her shoulder, held out as far as it goes: a tall one reaches farther than a dagger.</summary>
    static float ShieldReach(WieldPlan plan, WieldRig data)
    {
        if (plan.Shield == null || !data.Shields.TryGetValue(plan.Shield, out var own) || BodySprite.Part(own.File) is not { } picture) return 0f;
        var size = picture.GetSize();
        return (new Vector2(Math.Max(own.Grip.X, size.X - own.Grip.X), Math.Max(own.Grip.Y, size.Y - own.Grip.Y)).Length() + 28f) * BodySprite.ArtScale;
    }

    void TakeShield(WieldPlan plan, WieldRig data, WieldRig.Weapon weapon, WeaponWindow window)
    {
        DropShield();
        if (plan.Shield == null || !weapon.TakesShield || !data.Shields.TryGetValue(plan.Shield, out var own)
            || !data.ShieldPoses.TryGetValue("carry", out var carry) || BodySprite.Part(own.File) is not { } picture) return;
        _shield = plan.Shield;
        (_shieldAt, _shieldTilt) = carry;
        _shieldLast = Time.GetTicksMsec() / 1000.0;
        _shieldPointer = Pointer();
        window.SetShield(picture, own.Grip);
    }

    void DropShield()
    {
        _shield = null;
        ShieldMove = "";
        ShieldShove = 0f;
        _shieldPointerV = Vector2.Zero;
        _shieldClock = _shieldMoveAt = _nextBlock = 0;
        _nextBash = 0.8;                                                 // (not the very first thing she does)
    }

    void StartShieldMove(string move)
    {
        if (_shield == null || move is not ("block" or "bash")) return;
        ShieldMove = move;
        _shieldMoveAt = _shieldClock;
        _bashLanded = false;
        if (move == "bash") { ShieldBashes++; _nextBash = _shieldClock + BashCooldown; }
    }

    /// <summary>Where her far hand and the shield are now (null = she has none), and whether it blocks or bashes.</summary>
    (Vector2 At, float Tilt)? ShieldStep(WieldPlan plan, WieldRig data, bool right)
    {
        if (_shield == null) return null;
        var now = Time.GetTicksMsec() / 1000.0;
        var dt = now - _shieldLast;
        if (dt < 0.004) return (_shieldAt, _shieldTilt);                 // (shown twice in one frame)
        _shieldLast = now;
        var p = (Vector2)Pointer();
        _shieldPointerV = dt > 0.2 ? Vector2.Zero : _shieldPointerV.Lerp((p - _shieldPointer) / (float)dt, 0.5f);
        _shieldPointer = p;
        dt = Math.Min(dt, 0.05) * Math.Max(0.1f, WieldSpeed);
        _shieldClock += dt;

        var ready = WieldReady || plan.Duel != null && WieldHeld;        // (a spar has no ready stance of its own: she is ready all through it)
        var ui = BodySprite.UiFactor;
        var to = p - WieldShoulder;
        var distance = Math.Max(1f, to.Length());
        var ahead = to.X * (right ? 1f : -1f) > -10f * ui;
        var closing = -_shieldPointerV.Dot(to / distance);
        if (plan.Blocked != null && ready && ShieldMove == "" && ahead && _shieldClock >= _nextBlock && distance < BlockNear * ui && closing > BlockSpeed * ui)
        {
            StartShieldMove("block");
            ShieldBlocks++;
            _nextBlock = _shieldClock + BlockCooldown;
            _shieldPointerV = Vector2.Zero;
            plan.Blocked(to / distance);
        }
        else if (plan.Duel != null && plan.Bashed != null && ready && ShieldMove == "" && WieldSwing == "" && ahead
            && _shieldClock >= _nextBash && distance < BashNear * ui) StartShieldMove("bash");

        var t = _shieldClock - _shieldMoveAt;
        if (ShieldMove == "block" && t > BlockSeconds || ShieldMove == "bash" && t > BashSeconds) ShieldMove = "";
        var pose = ShieldMove switch { "block" => "block", "bash" => t < WindupSeconds ? "windup" : "bash", _ => ready ? "guard" : "carry" };
        if (data.ShieldPoses.TryGetValue(pose, out var want))
        {
            var quick = 1f - Mathf.Exp(-(ShieldMove == "" ? 12f : 40f) * (float)dt);
            _shieldAt = _shieldAt.Lerp(want.At, quick);
            _shieldTilt = Mathf.Lerp(_shieldTilt, want.Tilt, quick);
            ShieldShove = Mathf.Lerp(ShieldShove, pose == "bash" ? 7f : pose == "windup" ? -2f : 0f, quick);
        }
        if (pose == "bash" && t >= BashLands && !_bashLanded)
        {
            _bashLanded = true;
            if (ahead && _weaponWin is { } window && p.DistanceTo(window.ShieldMiddle) <= BashReach * ui) plan.Bashed?.Invoke(new Vector2(right ? 1f : -1f, -0.15f).Normalized());
        }
        return (_shieldAt, _shieldTilt);
    }
}
