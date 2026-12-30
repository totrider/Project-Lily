using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// The light show around a thing she digs up, in the colour of its rarity and stronger the rarer it is: a glow that follows
/// the find, twinkles, turning rays, a ring and sparks when it comes out of the ground and when she holds it up, a glint from
/// the hole before the last swing, and a puff of dust for junk. Drawn in code in her own window, in window pixels, behind her
/// body. It only runs while something of it is alive.
/// </summary>
public partial class FindFx : Node2D
{
    struct Bit
    {
        public Vector2 P, V;
        public float Age, Life, Size, Gravity;
        public Color C;
        public bool Star;
    }

    struct Ring
    {
        public Vector2 At;
        public float Age, Life, Radius;
        public Color C;
    }

    /// <summary>How far the glow reaches from the middle of the find, by level (window px).</summary>
    public static readonly float[] GlowRadius = { 0, 22, 28, 34, 40 };
    /// <summary>How far anything of the show reaches from the middle of the find, by level: the window lets that much through.</summary>
    public static readonly float[] Reach = { 0, 26, 34, 50, 66 };

    readonly List<Bit> _bits = new();
    readonly List<Ring> _rings = new();
    readonly RandomNumberGenerator _rng = new();
    Color _colour = Colors.White;
    Vector2 _at;
    float _strength = 1f, _aura, _time, _twinkleDue;
    bool _auraOn;

    /// <summary>The size of one art pixel on the screen.</summary>
    public float Pixel { get; set; } = 2f;
    /// <summary>0 = nothing, 1 glow, 2 + twinkles, 3 + rays, 4 + more of everything.</summary>
    public int Level { get; private set; }
    public bool AuraOn => _auraOn && Level > 0;
    /// <summary>Counted for the self-test.</summary>
    public int Bursts { get; private set; }
    public int Glints { get; private set; }
    public int Puffs { get; private set; }
    public bool Alive => IsProcessing();

    public override void _Ready()
    {
        _rng.Randomize();
        SetProcess(false);
    }

    /// <summary>The glow around the find: its colour and level; it fades in and follows <see cref="Follow"/>.</summary>
    public void Aura(Color colour, int level)
    {
        _colour = colour;
        Level = Math.Clamp(level, 0, GlowRadius.Length - 1);
        _auraOn = Level > 0;
        if (_auraOn) Wake();
    }

    /// <summary>The find is gone: the glow fades, what is in the air finishes.</summary>
    public void AuraOff()
    {
        _auraOn = false;
    }

    /// <summary>Everything stops at once (she was interrupted).</summary>
    public void Clear()
    {
        _auraOn = false;
        _aura = 0;
        Level = 0;
        _bits.Clear();
        _rings.Clear();
        SetProcess(false);
        QueueRedraw();
    }

    /// <summary>Where the find is now (window px) and how much of it there is (its alpha times its scale).</summary>
    public void Follow(Vector2 at, float strength)
    {
        _at = at;
        _strength = Mathf.Clamp(strength, 0f, 1f);
    }

    /// <summary>A ring that widens and sparks thrown outward from <paramref name="at"/>; two rings at the highest level.</summary>
    public void Burst(Vector2 at, Color colour, int level)
    {
        if (level < 1) return;
        Bursts++;
        var reach = Reach[Math.Clamp(level, 0, Reach.Length - 1)];
        _rings.Add(new Ring { At = at, Life = 0.45f, Radius = reach * 0.8f, C = colour });
        if (level >= 4) _rings.Add(new Ring { At = at, Age = -0.15f, Life = 0.55f, Radius = reach, C = colour.Lerp(Colors.White, 0.5f) });
        for (var i = 0; i < Effects.Few(4 + level * 5); i++)
        {
            var dir = Vector2.Right.Rotated(_rng.RandfRange(0, Mathf.Tau));
            var life = _rng.RandfRange(0.35f, 0.7f);
            _bits.Add(new Bit
            {
                P = at, V = dir * (reach / life) * _rng.RandfRange(0.5f, 1f) + new Vector2(0, -30), Life = life, Gravity = 160,
                Size = _rng.Randf() < 0.3f ? Pixel * 2 : Pixel, C = colour.Lerp(Colors.White, _rng.RandfRange(0.1f, 0.8f)), Star = _rng.Randf() < 0.35f,
            });
        }
        Wake();
    }

    /// <summary>Something glints in the ground at <paramref name="at"/>: a few twinkles that rise a little.</summary>
    public void Glint(Vector2 at, Color colour, int level)
    {
        if (level < 1) return;
        Glints++;
        for (var i = 0; i < 2 + level; i++)
            _bits.Add(new Bit
            {
                P = at + new Vector2(_rng.RandfRange(-14, 14), _rng.RandfRange(-12, 0)), V = new Vector2(0, _rng.RandfRange(-22, -8)),
                Age = -i * 0.07f, Life = _rng.RandfRange(0.35f, 0.6f), Size = Pixel, C = colour.Lerp(Colors.White, 0.6f), Star = true,
            });
        Wake();
    }

    /// <summary>A puff of dust at <paramref name="at"/>: it was only junk.</summary>
    public void Dust(Vector2 at)
    {
        Puffs++;
        Color[] greys = { new("8a8378"), new("6e665c"), new("a39a8b"), new("57504a") };
        for (var i = 0; i < Effects.Few(12); i++)
        {
            var life = _rng.RandfRange(0.4f, 0.8f);
            _bits.Add(new Bit
            {
                P = at + new Vector2(_rng.RandfRange(-6, 6), 0), V = new Vector2(_rng.RandfRange(-46, 46), _rng.RandfRange(-40, -8)), Life = life,
                Gravity = -12, Size = Pixel * (_rng.Randf() < 0.5f ? 2 : 3), C = greys[_rng.RandiRange(0, greys.Length - 1)],
            });
        }
        Wake();
    }

    void Wake()
    {
        SetProcess(true);
        QueueRedraw();
    }

    public override void _Process(double delta)
    {
        var dt = (float)delta;
        _time += dt;
        _aura = Mathf.MoveToward(_aura, _auraOn ? 1f : 0f, dt * (_auraOn ? 3.5f : 5f));
        for (var i = _bits.Count - 1; i >= 0; i--)
        {
            var b = _bits[i];
            b.Age += dt;
            if (b.Age >= b.Life) { _bits.RemoveAt(i); continue; }
            if (b.Age > 0)
            {
                b.V = new Vector2(b.V.X * (1f - 1.5f * dt), b.V.Y + b.Gravity * dt);
                b.P += b.V * dt;
            }
            _bits[i] = b;
        }
        for (var i = _rings.Count - 1; i >= 0; i--)
        {
            var r = _rings[i];
            r.Age += dt;
            if (r.Age >= r.Life) { _rings.RemoveAt(i); continue; }
            _rings[i] = r;
        }
        // twinkles around the find while it glows
        if (_auraOn && Level >= 2 && _strength > 0.6f && (_twinkleDue -= dt) <= 0)
        {
            _twinkleDue = Effects.Every(_rng.RandfRange(0.5f, 1.2f) / Level);
            var radius = GlowRadius[Level];
            var p = _at + Vector2.Right.Rotated(_rng.RandfRange(0, Mathf.Tau)) * _rng.RandfRange(radius * 0.4f, radius);
            if (p.Y > Pixel * 2)
                _bits.Add(new Bit { P = p, V = new Vector2(0, -6), Life = _rng.RandfRange(0.35f, 0.6f), Size = Pixel, C = _colour.Lerp(Colors.White, 0.7f), Star = true });
        }
        if (!_auraOn && _aura <= 0 && _bits.Count == 0 && _rings.Count == 0) SetProcess(false);
        QueueRedraw();
    }

    Vector2 Snap(Vector2 p) => (p / Pixel).Round() * Pixel;

    public override void _Draw()
    {
        var a = _aura * _strength;
        if (a > 0.01f && Level > 0)
        {
            var room = Math.Max(6f, _at.Y - 2f);                               // (the window ends above the find)
            // rays first, turning slowly; each is cut off where the window ends
            if (Level >= 3)
            {
                var n = Level >= 4 ? 10 : 6;
                var length = Reach[Level] - 2f;
                for (var i = 0; i < n; i++)
                {
                    var angle = _time * 0.5f + i * Mathf.Tau / n;
                    var dir = Vector2.Right.Rotated(angle);
                    var len = length * (i % 2 == 0 ? 1f : 0.68f) * (1f + 0.06f * Mathf.Sin(_time * 4f + i));
                    if (dir.Y < -0.01f) len = Math.Min(len, room / -dir.Y);
                    var side = dir.Orthogonal() * len * 0.11f;
                    var c0 = new Color(_colour.Lerp(Colors.White, 0.35f), 0.5f * a);
                    var c1 = new Color(_colour, 0f);
                    DrawPolygon(new[] { _at, _at + dir * len + side, _at + dir * len - side }, new[] { c0, c1, c1 });
                }
            }
            var radius = Math.Min(GlowRadius[Level], room) * (1f + 0.05f * Mathf.Sin(_time * 3f));
            for (var i = 0; i < 4; i++)
                DrawCircle(_at, radius * (1f - i * 0.22f), new Color(_colour.Lerp(Colors.White, i * 0.15f), (0.07f + 0.02f * Level) * a));
        }
        foreach (var r in _rings)
        {
            if (r.Age <= 0) continue;
            var t = r.Age / r.Life;
            DrawArc(r.At, Math.Max(2f, r.Radius * Mathf.Sqrt(t)), 0, Mathf.Tau, 28, new Color(r.C, (1f - t) * 0.9f), Pixel);
        }
        foreach (var b in _bits)
        {
            if (b.Age <= 0) continue;
            var t = b.Age / b.Life;
            var alpha = b.Star ? Mathf.Sin(t * Mathf.Pi) : 1f - t * t;
            var c = new Color(b.C, alpha);
            var p = Snap(b.P);
            if (b.Star)
            {
                // a four-pointed twinkle, one art pixel thick
                DrawRect(new Rect2(p - new Vector2(b.Size * 1.5f, b.Size * 0.5f), new Vector2(b.Size * 3, b.Size)), c);
                DrawRect(new Rect2(p - new Vector2(b.Size * 0.5f, b.Size * 1.5f), new Vector2(b.Size, b.Size * 3)), c);
            }
            else DrawRect(new Rect2(p - Vector2.One * b.Size / 2f, Vector2.One * b.Size), c);
        }
    }
}
