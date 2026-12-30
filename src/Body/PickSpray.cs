using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// What the pickaxe throws up where it bites, besides the earth (<see cref="BodySprite.Chips"/>): shards, sparks, leaves, dust, lightning
/// along the ground... by the pick that strikes (GearArt.Sprays; the same motion as lily_pick_gear.spray). Whole art pixels in her own
/// window; drawn frame by frame only while something flies.
/// </summary>
public sealed partial class PickSpray : Node2D
{
    static readonly Color White = Colors.White, Blue = new("a8e4ff"), Deep = new("4c9cf0", 0.7f);

    readonly record struct Bit(GearArt.Spray Kind, Vector2 At, float Start, float Life, Color Colour, float Dx, float Top, float R4, float R5);
    readonly record struct Bolt(Vector2 At, int Way, int[] Rows);

    readonly List<(Bit Bit, double Born)> _bits = new();
    readonly List<(Bolt Bolt, double Born)> _bolts = new();
    readonly RandomNumberGenerator _rng = new();
    double _time;

    /// <summary>How many bits have flown since the start, and how many are flying (for the self-test).</summary>
    public int Flown { get; private set; }
    public int Flying => _bits.Count + _bolts.Count;

    public override void _Ready() => SetProcess(false);

    /// <summary>A pick bites at a point (window px).</summary>
    public void Strike(string pick, Vector2 at)
    {
        if (!GearArt.Sprays.TryGetValue(pick, out var kinds)) return;
        var from = at / BodySprite.ArtScale;
        foreach (var kind in kinds)
        {
            if (kind.Arc)
            {
                foreach (var way in new[] { -1, 1 })
                {
                    var rows = new int[26];
                    var y = 0;
                    for (var k = 0; k < rows.Length; k++) rows[k] = y = Math.Clamp(y + _rng.RandiRange(-1, 1) * (k % 2 == 1 ? 1 : 2), -4, 0);
                    _bolts.Add((new Bolt(from, way, rows), _time));
                    Flown++;
                }
                continue;
            }
            var n = Effects.Few(kind.Count);
            for (var i = 0; i < n; i++)
            {
                _bits.Add((new Bit(kind, from, kind.Late * i / Math.Max(1, n - 1), _rng.RandfRange(kind.Life.X, kind.Life.Y), kind.Colours[_rng.RandiRange(0, kind.Colours.Length - 1)],
                    (i % 2 == 1 ? 1 : -1) * _rng.RandfRange(0.25f, 1f) * kind.Side, _rng.RandfRange(kind.Up.X, kind.Up.Y), _rng.Randf(), _rng.Randf()), _time));
                Flown++;
            }
        }
        SetProcess(true);
        QueueRedraw();
    }

    /// <summary>Whatever still flies is gone.</summary>
    public void Clear()
    {
        _bits.Clear();
        _bolts.Clear();
        SetProcess(false);
        QueueRedraw();
    }

    public override void _Process(double delta)
    {
        _time += delta;
        _bits.RemoveAll(b => _time - b.Born >= b.Bit.Start + b.Bit.Life);
        _bolts.RemoveAll(b => _time - b.Born >= 0.22);
        if (Flying == 0) SetProcess(false);
        QueueRedraw();
    }

    public override void _Draw()
    {
        var p = BodySprite.ArtScale;
        Paint((x, y, colour) => DrawRect(new Rect2(x * p, y * p, p, p), colour));
    }

    static Vector2 Where(in Bit b, float f)
    {
        var k = b.Kind;
        var back = 1f - f;
        var rise = k.Fall == 1f ? 4f * f * back : 1f - back * back * back - Math.Max(0f, k.Fall) * f * f * 1.5f + Math.Max(0f, -k.Fall) * f * 9f;
        return new Vector2(b.At.X + b.Dx * (1f - Mathf.Pow(back, 1.7f)) + k.Sway * Math.Min(1f, f * 3f) * Mathf.Sin(f * 7f + b.R4 * 6f), b.At.Y - Math.Max(0f, rise * b.Top));
    }

    /// <summary>Everything that flies right now, as art pixels (also for the self-test's pictures).</summary>
    public void Paint(Action<int, int, Color> put)
    {
        void Dot(float x, float y, Color colour, float k = 1f)
        {
            if (k > 0.03f) put(Mathf.FloorToInt(x), Mathf.FloorToInt(y), colour with { A = colour.A * k });
        }
        foreach (var (bolt, born) in _bolts)
        {
            // runs off along the ground and is gone from her feet outward
            var t = (float)(_time - born);
            for (var k = Math.Max(0, (int)((t - 0.1f) * 220f)); k < Math.Min(bolt.Rows.Length, (int)(26 * (t + 0.05f) / 0.1f)); k++)
            {
                Dot(bolt.At.X + bolt.Way * (k + 1), bolt.At.Y + bolt.Rows[k], k % 3 != 0 ? White : Blue);
                Dot(bolt.At.X + bolt.Way * (k + 1), bolt.At.Y + bolt.Rows[k] + 1, Deep);
            }
        }
        foreach (var (b, born) in _bits)
        {
            var age = (float)(_time - born) - b.Start;
            if (age < 0f || age >= b.Life) continue;
            var f = age / b.Life;
            var fade = Math.Min(1f, (1f - f) / 0.3f);
            var at = Where(b, f);
            if (b.Kind.Shape == "puff")
            {
                var (x, y) = (b.At.X + b.Dx * (1f - (1f - f) * (1f - f)), b.At.Y - 1f - b.Top * f);
                var size = b.Kind.Size * (0.5f + 0.6f * f) * (0.8f + 0.4f * b.R5);
                for (var py = Mathf.FloorToInt(y - size); py <= Math.Min(b.At.Y, y + size); py++)
                    for (var px = Mathf.FloorToInt(x - size); px <= x + size; px++)
                        if (new Vector2(px - x, py - y).Length() <= size) Dot(px, py, b.Colour, 0.6f * (1f - f));
            }
            else if (b.Kind.Shape == "streak")
                for (var k = 5; k >= 0; k--)                                 // drawn along the way it flies
                {
                    var q = Where(b, Math.Max(0f, f - k * 0.03f));
                    Dot(q.X, q.Y, k > 1 ? b.Colour : White, fade * (1f - k * 0.13f));
                }
            else
            {
                var pixels = GearArt.BitShapes[b.Kind.Shape];
                var flip = b.R5 > 0.5f ^ (b.Kind.Sway > 0f && (int)(f * 5f) % 2 == 1) ? -1 : 1;
                for (var k = 0; k < (b.R4 > 0.25f || b.Kind.Sway > 0f ? pixels.Length : Math.Min(2, pixels.Length)); k++)
                    Dot(at.X + pixels[k].X * flip, at.Y + pixels[k].Y, b.Colour, fade);
            }
        }
    }
}
