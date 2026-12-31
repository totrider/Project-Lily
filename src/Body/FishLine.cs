using System;
using Godot;

namespace Lily.Body;

/// <summary>
/// What hangs on her fishing line, as physics: the end of the line (a bobber's knot, or a fish's mouth) on a cord of a given length from
/// the rod's tip, the fish's tail behind it, and the rod itself, which bends under the pull and springs back. While <see cref="Pinned"/>
/// (floating, or a fish pulling under the water) the end stays where it is put and only the rod moves. Art pixels, y down.
/// </summary>
public sealed class FishLine
{
    public const float Gravity = 420f;
    const float Tick = 1f / 240f, Spring = 420f, Drag = 9f, MostBend = 20f;

    public Vector2 Mouth { get; private set; }
    public Vector2 Tail { get; private set; }
    Vector2 _mouthV, _tailV;
    float _left, _bendV, _pull;

    /// <summary>The cord's length. The end may be nearer to the tip (the line hangs slack), never further.</summary>
    public float Rope { get; set; } = 10f;
    /// <summary>From its mouth to its tail; 0 = nothing hangs there but the bobber.</summary>
    public float Length { get; private set; }
    /// <summary>How far the rod bends under what hangs still on the line (art px at its tip).</summary>
    public float Weight { get; set; } = 0.5f;
    /// <summary>The end is held (by the water): this is how far the rod is bent by it.</summary>
    public bool Pinned { get; private set; }
    public float Load { get; set; }
    /// <summary>The bend of the rod's tip now.</summary>
    public float Bend { get; private set; }
    /// <summary>True once the cord has caught what was flung up on it.</summary>
    public bool Caught { get; private set; }

    /// <summary>The way the fish lies: from its mouth to its tail (straight down with nothing on the line).</summary>
    public Vector2 Along => Length > 0f && Mouth.DistanceTo(Tail) > 0.01f ? (Tail - Mouth).Normalized() : Vector2.Down;

    /// <summary>Only the bobber, hanging still below the tip.</summary>
    public void Hang(Vector2 tip, float rope)
    {
        (Rope, Length, Weight, Pinned, Caught) = (rope, 0f, 0.5f, false, true);
        (Mouth, _mouthV) = (tip + new Vector2(0, rope), Vector2.Zero);
    }

    /// <summary>The end is held at a place.</summary>
    public void Pin(Vector2 at) => (Mouth, _mouthV, Pinned, Length) = (at, Vector2.Zero, true, 0f);

    /// <summary>Something comes out of the water at the end of the line, thrown up with this speed; the cord is slack at first.</summary>
    public void Fling(Vector2 speed, float length, float weight)
    {
        (Pinned, Caught, Length, Weight, Rope) = (false, false, length, weight, 1000f);
        Tail = Mouth + new Vector2(0, length);
        (_mouthV, _tailV) = (speed, speed);
    }

    /// <summary>It is off the hook: only the bobber is left, where the mouth was.</summary>
    public void Drop() => (Length, Weight, Pinned, Caught) = (0f, 0.5f, false, true);

    /// <summary>It lashes with its tail.</summary>
    public void Lash(float speed) => _tailV += new Vector2(-Along.Y, Along.X) * speed;

    /// <summary>The rod whips (art px/s at its tip; positive = down).</summary>
    public void Whip(float speed) => _bendV += speed;

    /// <summary>One step on; <paramref name="tip"/> = where the rod's tip is for a bend.</summary>
    public void Step(float seconds, Func<float, Vector2> tip)
    {
        _left = Math.Min(_left + seconds, 0.5f);
        for (; _left >= Tick; _left -= Tick)
        {
            if (!Pinned) Swing(tip(Bend));
            var want = Pinned ? Load : Weight * Math.Min(_pull, 4f);
            _bendV += ((want - Bend) * Spring - _bendV * Drag) * Tick;
            Bend = Mathf.Clamp(Bend + _bendV * Tick, -MostBend * 0.4f, MostBend);
        }
    }

    void Swing(Vector2 tip)
    {
        var kept = MathF.Exp(-(Caught ? 1.5f : 0f) * Tick);
        Vector2 mouth0 = Mouth, tail0 = Tail;
        _mouthV = (_mouthV + new Vector2(0, Gravity * Tick)) * kept;
        _tailV = (_tailV + new Vector2(0, Gravity * Tick)) * kept;
        var mouth = Mouth + _mouthV * Tick;
        var tail = Tail + _tailV * Tick;
        var held = 0f;
        for (var i = 0; i < 4; i++)
        {
            if (Length > 0f)
            {
                var d = tail - mouth;
                var off = d.Normalized() * ((d.Length() - Length) / 2f);
                mouth += off;
                tail -= off;
            }
            var out_ = mouth - tip;
            var over = out_.Length() - Rope;
            if (over <= 0f) continue;
            mouth -= out_.Normalized() * over;
            held += over;
            Caught = true;
        }
        // in parts of what holds it up when it hangs still
        _pull = Mathf.Lerp(_pull, held / (Gravity * Tick * Tick * (Length > 0f ? 2f : 1f)), 0.12f);
        _mouthV = ((mouth - mouth0) / Tick).LimitLength(900f);
        _tailV = Length > 0f ? ((tail - tail0) / Tick).LimitLength(900f) : Vector2.Zero;
        (Mouth, Tail) = (mouth, Length > 0f ? tail : mouth);
    }
}
