using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// What a bite stirs up at the float: rings on the surface and bits thrown from it, again and again while the float is under,
/// and one bigger burst as it comes out. A pull on the line moves it about (<see cref="X"/>), and what comes out drips. Each water has its own look (fishing.json 'splash'). Everything is in art pixels around
/// the float, drawn as blocks by <see cref="FishingWindow"/>.
/// </summary>
public sealed class FishSplash
{
    /// <summary>
    /// <see cref="Kind"/>: drop, glob (slime, mud), chip (ice), grain (sand), ember (fire), spark (light) or mote (rises and
    /// drifts). <see cref="Tones"/>: light, middle, dark.
    /// </summary>
    public sealed record Style(string Kind, Color[] Tones)
    {
        public static readonly Style Water = new("drop", new[] { new Color("ffffff"), new Color("bfe6ff"), new Color("4f8fc8") });
    }

    sealed class Bit
    {
        public Vector2 At, Speed;
        public float Age, Life;
        public int Size;
    }

    const float Every = 0.45f, RingLife = 0.7f;

    readonly List<Bit> _bits = new();
    readonly List<(float Age, float X)> _rings = new();     // below 0 = not begun
    Style _style = Style.Water;
    float _next;
    bool _going;

    public bool Alive => _going || _bits.Count > 0 || _rings.Count > 0;

    /// <summary>How far beside the float's place the next bits come up.</summary>
    public float X { get; set; }

    public void Begin(Style style)
    {
        Clear();
        _style = style;
        _going = true;
        _next = Every;
        Burst(1f);
    }

    /// <summary>It comes out: no more after this one.</summary>
    public void Yank(float strength = 1.5f)
    {
        if (!_going) return;
        _going = false;
        Burst(strength);
    }

    /// <summary>One small or big splash by itself.</summary>
    public void Plop(Style style, float strength)
    {
        _style = style;
        Burst(strength);
    }

    /// <summary>A drop falls off what has come out (art px from the float's place).</summary>
    public void Drip(Vector2 at)
    {
        if (Effects.Light) return;
        _bits.Add(new Bit { At = at + new Vector2(Between(-3, 3), Between(-3, 3)), Speed = new Vector2(Between(-14, 14), Between(-10, 20)), Life = 0.9f, Size = GD.Randf() < 0.3f ? 3 : 2 });
    }

    public void Clear()
    {
        _going = false;
        X = 0f;
        _bits.Clear();
        _rings.Clear();
    }

    static float Between(float a, float b) => (float)GD.RandRange(a, b);

    void Burst(float strength)
    {
        _rings.Add((0f, X));
        if (!Effects.Light) _rings.Add((-0.18f, X));
        // how many, how far to the sides, how high, how long, how big
        var (count, side, low, high, life, size) = _style.Kind switch
        {
            "glob" => (9, 34f, 60f, 100f, 0.9f, 4),
            "chip" => (14, 45f, 80f, 130f, 0.75f, 3),
            "grain" => (44, 42f, 45f, 100f, 0.7f, 2),
            "ember" => (20, 30f, 45f, 90f, 1.0f, 3),
            "spark" => (12, 38f, 45f, 90f, 0.9f, 3),
            "mote" => (20, 26f, 20f, 50f, 1.2f, 3),
            _ => (18, 42f, 70f, 125f, 0.8f, 3),
        };
        for (var i = 0; i < Effects.Few((int)Math.Round(count * strength)); i++)
            _bits.Add(new Bit
            {
                At = new Vector2(X + Between(-7, 7), Between(-2, 1)),
                Speed = new Vector2(Between(-side, side), -Between(low, high) * (0.8f + 0.2f * strength)),
                Life = life * Between(0.7f, 1.15f),
                Size = GD.Randf() < 0.3f ? size : Math.Max(1, size - 1),
            });
    }

    public void Step(float delta)
    {
        if (_going && (_next -= delta) <= 0f)
        {
            _next += Every;
            Burst(0.6f);
        }
        var gravity = _style.Kind switch { "glob" => 140f, "chip" => 220f, "grain" => 190f, "ember" => -10f, "spark" => 45f, "mote" => -22f, _ => 190f };
        for (var i = _bits.Count - 1; i >= 0; i--)
        {
            var b = _bits[i];
            b.Age += delta;
            b.Speed.Y += gravity * delta;
            if (_style.Kind is "ember" or "mote") b.Speed *= MathF.Pow(0.3f, delta);
            b.At += b.Speed * delta;
            // gone when its time is up, or when it falls back into the water
            if (b.Age >= b.Life || (b.At.Y > 3f && b.Speed.Y > 0f)) _bits.RemoveAt(i);
        }
        for (var i = _rings.Count - 1; i >= 0; i--)
        {
            _rings[i] = (_rings[i].Age + delta, _rings[i].X);
            if (_rings[i].Age >= RingLife) _rings.RemoveAt(i);
        }
    }

    /// <summary>Every block to draw: its corner and size in art pixels from the float.</summary>
    public void Draw(Action<Vector2, Vector2, Color> block)
    {
        var (light, mid, dark) = (_style.Tones[0], _style.Tones[1], _style.Tones[2]);
        void Px(float x, float y, Color c, int w = 1, int h = 1) => block(new Vector2(MathF.Round(x), MathF.Round(y)), new Vector2(w, h), c);

        foreach (var (age, middle) in _rings)
        {
            if (age < 0f) continue;
            var f = age / RingLife;
            var rx = 6f + 26f * f;
            var steps = (int)(rx * 4);
            for (var i = 0; i < steps; i++)
            {
                if (f > 0.6f && i % 3 == 0) continue;           // it breaks up as it dies
                var a = i * MathF.Tau / steps;
                var (x, y) = (middle + MathF.Cos(a) * rx, 1f + MathF.Sin(a) * rx * 0.28f);
                Px(x, y + 1, dark);                             // a shadow under it, or pale water swallows it
                Px(x, y, f < 0.6f ? light : mid);
            }
        }

        // the bits are gathered first, so that one dark outline can go under all of them
        var bits = new List<(Vector2 At, Vector2 Size, Color Tone)>();
        void Bit(float x, float y, Color c, int w = 1, int h = 1) => bits.Add((new Vector2(MathF.Round(x), MathF.Round(y)), new Vector2(w, h), c));

        // a round dot d across: two crossed bars, so the corners are missing
        void Dot(float x, float y, Color c, int d)
        {
            if (d < 3) { Bit(x, y, c, d, d); return; }
            Bit(x + 1, y, c, d - 2, d);
            Bit(x, y + 1, c, d, d - 2);
        }

        foreach (var b in _bits)
        {
            var old = b.Age / b.Life;
            var (x, y) = (b.At.X, b.At.Y);
            var tone = old < 0.45f ? light : old < 0.75f ? mid : dark;
            switch (_style.Kind)
            {
                case "glob":                                    // a round blob with a shine on it
                    Dot(x - 1, y - 1, mid, b.Size + 1);
                    Bit(x, y, light);
                    break;
                case "chip":                                    // a slanted sliver
                    Bit(x, y, light);
                    Bit(x + (b.Speed.X < 0 ? 1 : -1), y + 1, mid);
                    if (b.Size > 1) Bit(x + (b.Speed.X < 0 ? 2 : -2), y + 2, dark);
                    break;
                case "grain":
                    Bit(x, y, b.Size > 0 && ((int)(b.Life * 100) & 1) == 0 ? mid : light);
                    Bit(x, y + 1, dark);
                    break;
                case "spark":                                   // a twinkle: a cross that opens and shuts
                    Bit(x, y, light);
                    if ((int)(b.Age * 12) % 2 == 0)
                    {
                        Bit(x - b.Size, y, mid, b.Size);
                        Bit(x + 1, y, mid, b.Size);
                        Bit(x, y - b.Size, mid, 1, b.Size);
                        Bit(x, y + 1, mid, 1, b.Size);
                    }
                    break;
                case "ember":                                   // a little flame, its tongue upward
                    if (old < 0.6f && b.Size > 1)
                    {
                        Dot(x - 1, y, tone, 3);
                        Bit(x, y - b.Size + 1, tone, 1, b.Size - 1);
                    }
                    else Bit(x, y, tone);
                    break;
                case "mote":                                    // a soft round speck that shrinks
                    if (old < 0.6f && b.Size > 1) Dot(x - 1, y - 1, tone, b.Size > 2 ? 4 : 3);
                    else Bit(x, y, tone);
                    break;
                default:                                        // a drop: a round head, its tail behind it
                    var rising = b.Speed.Y < 0;
                    if (b.Size > 2)
                    {
                        Bit(x - 1, y, light, 2, 2);
                        Bit(x - (b.Speed.X < 0 ? 0 : 1), rising ? y + 2 : y - 1, mid);
                    }
                    else
                    {
                        Bit(x, y, light);
                        Bit(x, rising ? y + 1 : y - 1, mid);
                    }
                    break;
            }
        }
        var edge = dark.Darkened(0.45f);
        foreach (var (at, size, _) in bits)
        {
            block(at - new Vector2(1, 0), size + new Vector2(2, 0), edge);
            block(at - new Vector2(0, 1), size + new Vector2(0, 2), edge);
        }
        foreach (var (at, size, tone) in bits) block(at, size, tone);
    }
}
