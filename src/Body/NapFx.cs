using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// The Zzz over her head while she naps: little pixel letters that rise from one point, drift to the side, grow and fade.
/// Drawn in code in her own window, in window pixels. It only runs while she sleeps.
/// </summary>
public partial class NapFx : Node2D
{
    struct Letter
    {
        public float Age;
        public float Wobble;
    }

    /// <summary>How far a letter rises and drifts before it is gone (window px), and the room its own size needs.</summary>
    public const float Rise = 56f, Drift = 26f, Room = 20f;
    const float Life = 2.8f, Every = 1.15f;

    static readonly Color Ink = new("1c2030"), Paper = new("ffffff");

    readonly List<Letter> _letters = new();
    readonly RandomNumberGenerator _rng = new();
    Vector2 _from;
    float _due;

    /// <summary>The size of one art pixel on the screen.</summary>
    public float Pixel { get; set; } = 2f;
    public bool Running => IsProcessing();
    /// <summary>How many letters have risen since the start (for the self-test).</summary>
    public int Risen { get; private set; }

    public override void _Ready()
    {
        _rng.Randomize();
        SetProcess(false);
    }

    /// <summary>Letters rise from <paramref name="from"/> (window px) until <see cref="End"/>.</summary>
    public void Begin(Vector2 from)
    {
        _from = from;
        _letters.Clear();
        _due = 0.5f;
        SetProcess(true);
        QueueRedraw();
    }

    public void End()
    {
        _letters.Clear();
        SetProcess(false);
        QueueRedraw();
    }

    public override void _Process(double delta)
    {
        var dt = (float)delta;
        for (var i = _letters.Count - 1; i >= 0; i--)
        {
            var l = _letters[i];
            l.Age += dt;
            if (l.Age >= Life) _letters.RemoveAt(i); else _letters[i] = l;
        }
        _due -= dt;
        if (_due <= 0f)
        {
            _due = Every;
            _letters.Add(new Letter { Wobble = _rng.RandfRange(0f, Mathf.Tau) });
            Risen++;
        }
        QueueRedraw();
    }

    public override void _Draw()
    {
        foreach (var l in _letters)
        {
            var t = l.Age / Life;
            var size = t < 0.3f ? 4 : t < 0.65f ? 5 : 6;                       // art pixels: it grows as it rises (3 was a dot, not a letter)
            var at = _from + new Vector2(Drift * t + Mathf.Sin(l.Wobble + t * 5f) * 3f, -Rise * t);
            at = (at / Pixel).Round() * Pixel;                                // on the art's pixel grid
            var alpha = t < 0.1f ? t / 0.1f : t > 0.6f ? (1f - t) / 0.4f : 1f;
            Stamp(at, size, new Color(Ink, alpha * 0.85f), true);
            Stamp(at, size, new Color(Paper, alpha), false);
        }
    }

    /// <summary>One "Z" of <paramref name="n"/> art pixels with its lower left corner at <paramref name="at"/>; outline = the same shape a pixel to every side.</summary>
    void Stamp(Vector2 at, int n, Color colour, bool outline)
    {
        for (var i = 0; i < n; i++)
        {
            Dot(at, i, 0, colour, outline);                                   // bottom bar
            Dot(at, i, n - 1, colour, outline);                               // top bar
            Dot(at, i, i, colour, outline);                                   // the stroke between them
        }
    }

    void Dot(Vector2 at, int x, int up, Color colour, bool outline)
    {
        var p = at + new Vector2(x, -up - 1) * Pixel;
        if (outline) DrawRect(new Rect2(p - Vector2.One * Pixel, Vector2.One * Pixel * 3), colour);
        else DrawRect(new Rect2(p, Vector2.One * Pixel), colour);
    }
}
