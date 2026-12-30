using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// Paper confetti as pixel art, for everything that throws it (<see cref="PopperWindow"/>, the jester's box in
/// <see cref="TrapWindow"/>): strips, squares, discs, stars, little curls and diamonds of foil. A bit both spins and tips over, so it
/// goes from broad to edge-on and shows its darker back; it is bent, so one half catches more light, and foil flashes as it faces
/// the viewer. Every pose is drawn on her pixel grid (nothing is turned on screen) and made once.
/// </summary>
public static class PaperBits
{
    public const int Strip = 0, Square = 1, Star = 2, Disc = 3, Curl = 4, Foil = 5;
    /// <summary>A lively mix: which kind the nth bit is.</summary>
    public static int Kind(int n) => Mix[n % Mix.Length];
    static readonly int[] Mix = { Strip, Star, Square, Curl, Strip, Disc, Foil, Strip, Square, Curl, Foil };

    /// <summary>A row of pixels of one tone (0 back in shade, 1 back, 2 shade, 3 paper, 4 light, 5 flash), from the bit's middle.</summary>
    public readonly record struct Run(int X, int Y, int Width, int Tone);

    const int Spins = 16, Tips = 16, Half = 6;
    static readonly Dictionary<(int, int, int), Run[]> Made = new();

    /// <summary>The bit as it looks spun and tipped by these angles (radians).</summary>
    public static Run[] Pose(int kind, float spin, float tip)
    {
        var key = (kind, Step(spin, Spins), Step(tip, Tips));
        if (!Made.TryGetValue(key, out var runs)) Made[key] = runs = Make(key.Item1, key.Item2 * MathF.Tau / Spins, key.Item3 * MathF.Tau / Tips);
        return runs;
    }

    static int Step(float angle, int steps) => (int)MathF.Round(angle / MathF.Tau * steps) & (steps - 1);

    /// <summary>What a tone looks like on paper of this colour.</summary>
    public static Color ToneOf(Color paper, int tone) => tone switch
    {
        0 => paper.Darkened(0.32f),
        1 => paper.Darkened(0.2f),
        2 => paper.Darkened(0.12f),
        4 => paper.Lightened(0.35f),
        5 => paper.Lightened(0.8f),
        _ => paper,
    };

    /// <summary>Draws it with its middle at <paramref name="at"/>, snapped to art pixels.</summary>
    public static void Draw(CanvasItem on, Vector2 at, float art, int kind, float spin, float tip, Color paper, float alpha)
    {
        var middle = (at / art).Floor();
        foreach (var r in Pose(kind, spin, tip))
            on.DrawRect(new Rect2((middle + new Vector2(r.X, r.Y)) * art, new Vector2(r.Width, 1) * art), new Color(ToneOf(paper, r.Tone), alpha));
    }

    /// <summary>True where the flat bit has paper; (u, v) in art pixels from its middle, v along its length.</summary>
    static bool Inside(int kind, float u, float v)
    {
        switch (kind)
        {
            case Strip: return MathF.Abs(u) <= 1.5f && MathF.Abs(v) <= 3.5f;
            case Square: return MathF.Abs(u) <= 2.1f && MathF.Abs(v) <= 2.1f;
            case Disc: return u * u + v * v <= 2.4f * 2.4f;
            case Foil: return MathF.Abs(u) / 2.3f + MathF.Abs(v) / 3.4f <= 1f;
            case Curl: return MathF.Abs(v) <= 4.5f && MathF.Abs(u - 1.7f * MathF.Sin(v * 0.95f)) <= 1.05f;
            default:                            // a five-pointed star
                var r = MathF.Sqrt(u * u + v * v);
                var a = MathF.Abs(Mathf.PosMod(MathF.Atan2(u, -v) + MathF.PI / 5, MathF.Tau / 5) - MathF.PI / 5) / (MathF.PI / 5);
                return r <= Mathf.Lerp(3.9f, 1.7f, a);
        }
    }

    static Run[] Make(int kind, float spin, float tip)
    {
        // tipping narrows it across its width; edge-on there is still a thin line of it
        var open = MathF.Cos(tip);
        var width = Math.Max(0.3f, MathF.Abs(open));
        var (sin, cos) = MathF.SinCos(spin);
        var on = new bool[Half * 2 + 1, Half * 2 + 1];
        var across = new float[Half * 2 + 1, Half * 2 + 1];
        for (var x = -Half; x <= Half; x++)
            for (var y = -Half; y <= Half; y++)
            {
                // it tips about its length, or a long thing about its middle, so both kinds of narrowing are seen
                var (u, v) = (x * cos + y * sin, y * cos - x * sin);
                if (kind is Strip or Curl) v /= Math.Max(kind == Curl ? 0.8f : 0.45f, width);     // (a curl squeezed further falls apart into dots)
                else u /= width;
                on[x + Half, y + Half] = Inside(kind, u, v);
                across[x + Half, y + Half] = kind is Strip or Curl ? v : u;
            }
        on[Half, Half] = true;
        var runs = new List<Run>();
        for (var y = 0; y <= Half * 2; y++)
        {
            Run? run = null;
            for (var x = 0; x <= Half * 2; x++)
            {
                if (!on[x, y]) { if (run is { } r) runs.Add(r); run = null; continue; }
                var low = y == Half * 2 || !on[x, y + 1];
                var lit = across[x, y] * (open < 0 ? -1 : 1) < -0.2f;            // the half bent toward the light
                var tone = open < -0.1f ? (low || !lit ? 0 : 1)
                    : kind == Foil && open > 0.92f ? (low ? 4 : 5)
                    : lit ? (low ? 3 : 4) : low ? 2 : 3;
                if (run is { } same && same.Tone == tone) run = same with { Width = same.Width + 1 };
                else { if (run is { } r) runs.Add(r); run = new Run(x - Half, y - Half, 1, tone); }
            }
            if (run is { } last) runs.Add(last);
        }
        return runs.ToArray();
    }
}
