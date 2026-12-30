using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// Paper lanterns rising over the screen (Chinese New Year): one, or a flock of near, middling and far ones. One click-through
/// window under the usual rules (<see cref="OverlayWindow"/>): it is made ready first (<see cref="Load"/>), over a column for a single lantern or
/// the whole screen for a flock, and only the part with lanterns in it is let through. They climb slowly, so the picture is drawn
/// 30 times a second at most, and nothing runs once the last one has faded near the top of the screen.
/// </summary>
public partial class LanternWindow : OverlayWindow
{
    static readonly string[] Sizes = { "big", "mid", "small" }, Papers = { "red", "amber", "rose" };
    static readonly float[] Climb = { 56f, 44f, 33f };      // px/s: far ones seem slower
    const float Tick = 1f / 30f, FadeShare = 0.2f, FlockSeconds = 15f, Lead = 70f;
    /// <summary>How far to each side of where it starts a single lantern may sway and drift (px).</summary>
    const float Room = 150f;

    sealed class Lantern
    {
        public Vector2 From;                                // where it starts (desktop px, its middle)
        public int Size, Paper;
        public float Age, Pace, Phase, Swing, Up;           // Age < 0: not on its way yet; Up = px climbed
    }

    readonly Painter _painter;
    readonly Texture2D[,,] _art = new Texture2D[3, 3, 3];
    readonly Texture2D[] _hers = new Texture2D[3];
    const int Hers = -1;                                    // (her own paper: red, with her claw print)
    readonly List<Lantern> _lanterns = new();
    readonly RandomNumberGenerator _rng = new();
    Rect2 _through;
    bool _ready;
    float _since, _wind;

    public LanternWindow()
    {
        for (var s = 0; s < 3; s++)
            for (var p = 0; p < 3; p++)
                for (var f = 0; f < 3; f++) _art[s, p, f] = GD.Load<Texture2D>($"res://assets/ui/lantern_{Sizes[s]}_{Papers[p]}_{f}.png");
        for (var f = 0; f < 3; f++) _hers[f] = GD.Load<Texture2D>($"res://assets/ui/lantern_hers_{f}.png");
        _painter = new Painter { Home = this, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        AddChild(_painter);
        SetProcess(false);
        _rng.Randomize();
    }

    static float K => BodySprite.UiFactor;

    /// <summary>The one in her hand: hers, with her claw print, without the light around it.</summary>
    public static Texture2D InHand => GD.Load<Texture2D>("res://assets/ui/lantern_hand.png");

    /// <summary>True from <see cref="Load"/> until the last one has faded (or it is put away).</summary>
    public bool Active { get; private set; }
    public int Count => _lanterns.Count;
    /// <summary>How fast they fly (the self-test speeds it up).</summary>
    public float Speed { get; set; } = 1f;
    /// <summary>Where those on their way are (desktop px, their middles), for the self-test.</summary>
    public IEnumerable<Vector2> Places => _lanterns.Where(l => l.Age >= 0).Select(At);
    public IEnumerable<int> Kinds => _lanterns.Select(l => l.Size);

    /// <summary>The column a lantern let go at <paramref name="from"/> needs on this screen.</summary>
    public static Rect2I Column(Vector2 from, Rect2I screen)
    {
        var x = (int)(from.X - Room * K);
        return new Rect2I(x, screen.Position.Y, (int)(2 * Room * K), Math.Min(screen.End.Y, (int)(from.Y + 60 * K)) - screen.Position.Y).Intersection(screen);
    }

    /// <summary>The window takes its place over <paramref name="box"/>, with nothing in it yet.</summary>
    public void Load(Rect2I box)
    {
        var generation = Restart();
        _lanterns.Clear();
        (Active, _ready, _through, _since) = (true, false, default, 0f);
        _wind = _rng.RandfRange(-3f, 3f) * K;
        SetProcess(false);
        Hold();
        _painter.QueueRedraw();
        box = Fit(box);
        Position = box.Position;
        Size = box.Size;
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!await Settle(generation)) return;
        _ready = true;
    }

    /// <summary>Her own lantern leaves her hand here.</summary>
    public void LetGo(Vector2 at) => Add(at, 0, Hers, 0f);

    /// <summary>A lantern drifts up from below the screen's edge, somewhere along the ground.</summary>
    public void Drift(float x, float ground)
    {
        var size = _rng.RandiRange(0, 1);
        Add(new Vector2(x, ground + _art[size, 0, 0].GetHeight() * BodySprite.ArtScale / 2f), size, _rng.RandiRange(0, 2), -0.3f);
    }

    /// <summary>A flock comes up from below the edge, spread over the window's width and some fifteen seconds: so many big, middle and small ones.</summary>
    public void Flock(IReadOnlyList<int> counts, float ground)
    {
        for (var s = 0; s < 3; s++)
        {
            var n = Effects.Few(counts[s]);
            for (var i = 0; i < n; i++)
            {
                // each in a strip of its own, in a mixed-up order, so that they neither bunch up nor climb like stairs
                var strip = (i * 5 + s * 2) % n;
                var share = Mathf.Lerp(0.04f, 0.96f, (strip + _rng.RandfRange(0.15f, 0.85f)) / n);
                Add(new Vector2(Position.X + Size.X * share, ground + _art[s, 0, 0].GetHeight() * BodySprite.ArtScale / 2f), s, _rng.RandiRange(0, 2), -(0.5f + FlockSeconds * (i + _rng.Randf()) / n));
            }
        }
        _lanterns.Sort((a, b) => b.Size.CompareTo(a.Size));                 // the far ones behind
    }

    void Add(Vector2 from, int size, int paper, float age)
    {
        if (!Active) return;
        _lanterns.Add(new Lantern
        {
            From = from, Size = size, Paper = paper, Age = age, Pace = Climb[size] * K * _rng.RandfRange(0.85f, 1.15f),
            Phase = _rng.Randf() * Mathf.Tau, Swing = _rng.RandfRange(5f, 13f) * K / (size + 1),
        });
        SetProcess(true);
    }

    Vector2 At(Lantern l)
    {
        // (it starts exactly where it was let go, and begins to sway from there)
        var sway = (Mathf.Sin(l.Age * 0.7f + l.Phase) - Mathf.Sin(l.Phase)) * l.Swing;
        var drift = Math.Clamp(_wind * l.Age, -60 * K, 60 * K);
        return l.From + new Vector2(sway + drift, -l.Up);
    }

    float Alpha(Vector2 at) => Math.Clamp((at.Y - Position.Y) / (Size.Y * FadeShare), 0f, 1f);

    public override void _Process(double delta)
    {
        _since += (float)Math.Clamp(delta, 0.0, 0.1);
        if (_since < Tick) return;
        var dt = _since * Speed;
        _since = 0f;
        foreach (var l in _lanterns)
        {
            l.Age += dt;
            if (l.Age > 0) l.Up += l.Pace * Math.Clamp(0.25f + l.Age / 2.5f, 0f, 1f) * dt;      // it takes a moment to get going
        }
        _lanterns.RemoveAll(l => l.Age > 0 && At(l).Y <= Position.Y + 1);
        if (_lanterns.Count == 0) { PutAway(); return; }
        LetThrough();
        _painter.QueueRedraw();
    }

    /// <summary>Only the part with lanterns in it is let through; it is set anew only when one is about to leave it.</summary>
    void LetThrough()
    {
        if (!_ready) return;
        Rect2? all = null;
        foreach (var l in _lanterns)
        {
            if (l.Age < 0) continue;
            var size = _art[l.Size, 0, 0].GetSize() * BodySprite.ArtScale;
            var r = new Rect2(At(l) - (Vector2)Position - size / 2, size).Grow(6);
            all = all?.Merge(r) ?? r;
        }
        if (all is not { } need) return;
        var window = new Rect2(Vector2.Zero, Size);
        if (_through.Size != Vector2.Zero && _through.Encloses(need.Intersection(window))) return;
        _through = need.Grow(Lead * K).Intersection(window);
        var (a, b) = (_through.Position, _through.End);
        DisplayServer.WindowSetMousePassthrough(new[] { a, new Vector2(b.X, a.Y), b, new Vector2(a.X, b.Y) }, GetWindowId());
    }

    /// <summary>They are gone: faded, or something full screen came in front, or she is hidden.</summary>
    public void PutAway()
    {
        Cancel();
        (Active, _ready) = (false, false);
        SetProcess(false);
        Hold();
        _lanterns.Clear();
        _painter.QueueRedraw();
        Size = IdleSize;
    }

    sealed partial class Painter : Node2D
    {
        static readonly int[] Flicker = { 0, 1, 0, 2, 0, 0, 1, 2 };
        public LanternWindow Home = null!;

        public override void _Draw()
        {
            if (!Home._ready) return;
            var art = BodySprite.ArtScale;
            foreach (var l in Home._lanterns)
            {
                if (l.Age < 0) continue;
                var at = Home.At(l);
                var flame = Flicker[(int)(l.Age * 6 + l.Phase * 4) % Flicker.Length];
                var picture = l.Paper == Hers ? Home._hers[flame] : Home._art[l.Size, l.Paper, flame];
                var size = picture.GetSize() * art;
                DrawTextureRect(picture, new Rect2(((at - (Vector2)Home.Position - size / 2) / art).Round() * art, size), false, new Color(1, 1, 1, Home.Alpha(at)));
            }
        }
    }
}
