using System;
using Godot;

namespace Lily.Body;

// How she dangles while she hangs (held by the pointer, on the claw line), on top of the swing about the grip:
//   the body turns a little under her arms, about the shoulder(s): a damped pendulum pushed by the grip's sideways acceleration and
//   by the swing speeding up or slowing down. The faster the whole of her swings, the stiffer it gets and the less room it has,
//   so in a whip-around she goes round as one piece.
//   the arm that holds nothing (one-handed hang) is a looser pendulum of its own.
//   held still, she wriggles: small pushes of her own at uneven moments, so she never hangs like a picture.
// Angles are radians, clockwise on screen (BodySprite.SetHang). Stepped only from the per-frame steps that already run while she hangs.
public partial class BodyController
{
    /// <summary>The body under the arms: natural frequency (rad/s), damping ratio, and the length (px) that turns the grip's acceleration into a push.</summary>
    public float DangleOmega { get; set; } = 8.5f;
    public float DangleDamping { get; set; } = 0.13f;
    public float DangleLength { get; set; } = 260f;
    /// <summary>How much of the swing's angular acceleration the body lags behind by.</summary>
    public float DangleCouple { get; set; } = 0.3f;
    /// <summary>Stiffening with the swing's speed (added to the squared frequency per (rad/s) squared).</summary>
    public float DangleStiffen { get; set; } = 2.5f;
    /// <summary>The swing speed (rad/s) at which the room to dangle is halved.</summary>
    public float DangleCalmSpeed { get; set; } = 5f;

    /// <summary>The limp arm: frequency, damping, push length, and how far it may swing either way (radians).</summary>
    public float LimpOmega { get; set; } = 10.5f;
    public float LimpDamping { get; set; } = 0.1f;
    public float LimpLength { get; set; } = 110f;
    public float LimpMax { get; set; } = 1.1f;

    /// <summary>Her own wriggling while she is held still: on or off, seconds between pushes, and their strength (rad/s).</summary>
    public bool DangleNudges { get; set; } = true;
    public (double Min, double Max) NudgeEvery { get; set; } = (0.7, 2.6);
    public (float Min, float Max) NudgeKick { get; set; } = (0.35f, 1.15f);

    float _dangle, _dangleV, _limp, _limpV, _dangleLastOmega, _dangleLastBody;
    double _nudgeIn;

    /// <summary>How far the body is turned under her arms right now, away from how it hangs at rest (radians, clockwise).</summary>
    public float Dangle => _dangle;
    /// <summary>How far the limp arm has swung from its rest (radians, clockwise).</summary>
    public float LimpSwing => _limp;
    /// <summary>How many pushes of her own she has given since the start (for the self-test).</summary>
    public int NudgeCount { get; private set; }

    void ResetDangle()
    {
        _dangle = 0; _dangleV = 0; _limp = 0; _limpV = 0; _dangleLastOmega = 0; _dangleLastBody = 0;
        _nudgeIn = GD.RandRange(NudgeEvery.Min, NudgeEvery.Max) * 0.5;
    }

    /// <summary>One push of her own: the body one way, the limp arm trailing the other.</summary>
    void Nudge(float strength)
    {
        var sign = Mathf.Abs(_dangle) > 0.02f ? -Mathf.Sign(_dangle) : (GD.Randf() < 0.5f ? -1f : 1f);     // mostly back across the middle
        if (GD.Randf() < 0.25f) sign = -sign;
        _dangleV += sign * strength;
        _limpV -= sign * strength * (float)GD.RandRange(0.5, 1.4);
        NudgeCount++;
    }

    /// <summary>Where her gripping hand is in her window right now (window px).</summary>
    public Vector2 GripInWindow => _sprite.HangGrip;

    /// <summary>Debug: her own wriggling on or off.</summary>
    public string DebugToggleNudges()
    {
        DangleNudges = !DangleNudges;
        return DangleNudges ? "held still, she wriggles by herself again" : "no wriggling of her own: held still she hangs still (the dangle from being moved stays)";
    }

    /// <summary>Debug / test: a push now (while she hangs).</summary>
    public string DebugNudge()
    {
        if (State != BodyState.Carried && !_hookActive) return "she is not hanging: pick her up first";
        Nudge(NudgeKick.Max);
        return "she wriggles";
    }

    /// <summary>
    /// Steps the dangle and the limp arm. <paramref name="accelX"/> = the grip's sideways acceleration (px/s2),
    /// <paramref name="swingSpeed"/> = how fast the whole of her turns about the grip (rad/s, clockwise),
    /// <paramref name="calm"/> = she is held still (her own wriggling may come).
    /// </summary>
    void DangleStep(float dt, float accelX, float swingSpeed, bool calm)
    {
        accelX = Mathf.Clamp(accelX, -9000f, 9000f);
        var alpha = Mathf.Clamp((swingSpeed - _dangleLastOmega) / dt, -150f, 150f);
        _dangleLastOmega = swingSpeed;
        var (lo, hi) = _sprite.DangleRange;
        var room = 1f / (1f + swingSpeed * swingSpeed / (DangleCalmSpeed * DangleCalmSpeed));
        lo *= room; hi *= room;

        if (calm && DangleNudges)
        {
            _nudgeIn -= dt;
            if (_nudgeIn <= 0)
            {
                _nudgeIn = GD.RandRange(NudgeEvery.Min, NudgeEvery.Max);
                Nudge((float)GD.RandRange(NudgeKick.Min, NudgeKick.Max));
            }
        }

        var steps = Mathf.Max(1, Mathf.CeilToInt(dt / 0.004f));      // small steps: it gets stiff when she is whipped round
        var h = dt / steps;
        var stiff = DangleOmega * DangleOmega + DangleStiffen * swingSpeed * swingSpeed;
        var drag = 2f * DangleDamping * Mathf.Sqrt(stiff);
        for (var i = 0; i < steps; i++)
        {
            _dangleV += (-stiff * _dangle - drag * _dangleV + accelX / DangleLength - DangleCouple * alpha) * h;
            _dangle += _dangleV * h;
            if (_dangle < lo) { _dangle = lo; if (_dangleV < 0) _dangleV *= -0.2f; }
            else if (_dangle > hi) { _dangle = hi; if (_dangleV > 0) _dangleV *= -0.2f; }
        }

        // the limp arm hangs from a shoulder that the swing and the dangle carry about
        var bodySpeed = swingSpeed + _dangleV;
        var bodyAlpha = Mathf.Clamp((bodySpeed - _dangleLastBody) / dt, -200f, 200f);
        _dangleLastBody = bodySpeed;
        var limpStiff = LimpOmega * LimpOmega + swingSpeed * swingSpeed;
        var limpDrag = 2f * LimpDamping * Mathf.Sqrt(limpStiff);
        for (var i = 0; i < steps; i++)
        {
            _limpV += (-limpStiff * _limp - limpDrag * _limpV + accelX / LimpLength - 0.8f * bodyAlpha) * h;
            _limp += _limpV * h;
            if (_limp < -LimpMax) { _limp = -LimpMax; if (_limpV < 0) _limpV *= -0.3f; }
            else if (_limp > LimpMax) { _limp = LimpMax; if (_limpV > 0) _limpV *= -0.3f; }
        }
    }
}
