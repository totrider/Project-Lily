using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// What comes out of a party popper, the one in her hand or the one she rigs on a window (<see cref="TrapWindow"/>): confetti and curly paper streamers, fired one way, at a round patch of the
/// screen. Every bit has a spot of its own inside that circle; it leaves the mouth fast, the air stops it about there, and it
/// flutters down. The window is made ready while she aims (<see cref="Load"/>), so the shot is seen from its first moment
/// (<see cref="Fire"/>). It only runs a frame callback while something is in the air.
/// </summary>
public partial class PopperWindow : OverlayWindow
{
    const float LifeSeconds = 5.5f, FadeSeconds = 1.2f;
    /// <summary>The circle's radius as a share of the screen's height, and at most this share of the way to it (so it stays a cone).</summary>
    const float RadiusShare = 0.2f, ConeShare = 0.45f;
    /// <summary>How far from the middle of the screen the circle's own middle may be (share of the screen), and how near her at least (px).</summary>
    const float Wander = 0.07f, NearestShot = 320f;
    const int ConfettiCount = 90, StreamerCount = 8, StreamerPoints = 24;
    const float StreamerStep = 5f;              // art px between two points of a streamer
    static readonly Color[] Mixed = { new("d8303c"), new("f5c832"), new("62b8f0"), new("6cc24a"), new("a060f0"), new("f06ab8"), new("f58a2c") };

    readonly Painter _painter = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
    /// <summary>The colours of the paper in the last shot.</summary>
    public IReadOnlyList<Color> Colours { get; private set; } = Mixed;
    readonly RandomNumberGenerator _rng = new();
    float _age, _ground;

    public PopperWindow()
    {
        AddChild(_painter);
        SetProcess(false);
        _rng.Randomize();
    }

    /// <summary>True from <see cref="Load"/> until the last of it has faded (or it is put away).</summary>
    public bool Active { get; private set; }
    /// <summary>True once it has gone off.</summary>
    public bool Fired { get; private set; }
    /// <summary>The middle and the radius of the patch of screen it is fired at (desktop px).</summary>
    public Vector2 Target { get; private set; }
    public float Radius { get; private set; }
    /// <summary>How fast it plays (the self-test speeds it up), and how long ago it went off (seconds, at that pace).</summary>
    public float Speed { get; set; } = 1f;
    public float Age => _age;
    /// <summary>Where the confetti is now (desktop px), for the self-test.</summary>
    public IEnumerable<Vector2> Confetti => _painter.Bits.Where(b => b.Life <= 0).Select(b => b.At + (Vector2)Position);
    public int Streamers => _painter.Ribbons.Count;

    static float K => BodySprite.UiFactor;
    static float Art => BodySprite.ArtScale;

    /// <summary>Where to fire from <paramref name="from"/>: near the middle of the screen, further on if that is too close to her.</summary>
    public static Vector2 PickTarget(Vector2 from, Rect2I screen, RandomNumberGenerator rng)
    {
        var size = (Vector2)screen.Size;
        var middle = (Vector2)screen.Position + size / 2
            + new Vector2(rng.RandfRange(-Wander, Wander) * size.X, rng.RandfRange(-Wander, Wander) * size.Y);
        return Reach(from, middle);
    }

    /// <summary><paramref name="at"/>, or as far on past it as a shot from <paramref name="from"/> needs to open up.</summary>
    public static Vector2 Reach(Vector2 from, Vector2 at)
    {
        var way = at - from;
        return way.Length() >= NearestShot * K ? at : from + (way.Length() < 1 ? Vector2.Up : way.Normalized()) * NearestShot * K;
    }

    /// <summary><see cref="OverlayWindow.Open"/>, and nothing of it ever catches a click: its window covers a good part of the screen.</summary>
    public void Open(Vector2I at, IDesktopSensor sensor)
    {
        Open(at);
        sensor.LetClicksThrough(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, GetWindowId()));
    }

    /// <summary>It is aimed from <paramref name="mouth"/> at <paramref name="target"/>: the window takes its place, with nothing to see yet.
    /// <paramref name="screen"/> is where the bits may fly, its bottom the ground; <paramref name="radius"/> is the circle's (px; 0 = a share of that screen's height).</summary>
    public void Load(Vector2 mouth, Vector2 target, Rect2I screen, float radius = 0f)
    {
        var generation = Restart();
        SetProcess(false);
        Hold();
        _painter.Clear();
        _painter.Visible = false;
        (Active, Fired, _age) = (true, false, 0f);
        Target = target;
        Radius = Math.Min(radius > 0 ? radius : screen.Size.Y * RadiusShare, (target - mouth).Length() * ConeShare);
        _ground = screen.End.Y;
        // everything between the mouth and the circle, with room for the drift, and all the way down: never onto another monitor
        var room = new Vector2(60, 60) * K;
        var low = mouth.Min(target - new Vector2(Radius, Radius)) - room;
        var high = mouth.Max(target + new Vector2(Radius, Radius)) + room;
        var box = new Rect2I((Vector2I)low.Floor(), (Vector2I)(new Vector2(high.X, Math.Max(high.Y, _ground)) - low).Ceil()).Intersection(screen);
        if (box.Size.X < 8 || box.Size.Y < 8) box = screen;
        box = Fit(box);
        Position = box.Position;
        Size = box.Size;
        Reveal(generation);
    }

    /// <summary>Bang: all of it leaves <paramref name="mouth"/> (desktop px) for the circle it was loaded for, in these colours (none = all of them).</summary>
    public void Fire(Vector2 mouth, IReadOnlyList<Color>? colours = null)
    {
        if (!Active || Fired) return;
        Colours = colours is { Count: > 0 } ? colours : Mixed;
        Fired = true;
        _age = 0f;
        var from = mouth - (Vector2)Position;
        var to = Target - (Vector2)Position;
        var ahead = to - from;
        // a random spot in the circle, evenly spread over it (aimed a little high: it sinks on the way)
        Vector2 Spot(float share) => to + new Vector2(0, -40 * K) + Vector2.Right.Rotated(_rng.Randf() * Mathf.Tau) * Radius * share * Mathf.Sqrt(_rng.Randf());

        for (var i = 0; i < Effects.Few(ConfettiCount); i++)
        {
            var drag = _rng.RandfRange(3.2f, 5.2f);
            _painter.Bits.Add(new Bit
            {
                At = from, Drag = drag, Velocity = (Spot(1f) - from) * drag,      // the air stops it after velocity / drag: at its spot
                Colour = Colours[i % Colours.Count], Shape = PaperBits.Kind(i), Spin = _rng.RandfRange(-4f, 4f),
                Phase = _rng.Randf() * Mathf.Tau, Pace = _rng.RandfRange(5f, 11f),
            });
        }
        for (var i = 0; i < Effects.Few(StreamerCount); i++)
        {
            var drag = _rng.RandfRange(3.4f, 4.6f);
            var ribbon = new Ribbon
            {
                Points = Enumerable.Repeat(from, StreamerPoints).ToArray(), Drag = drag, Velocity = (Spot(0.95f) - from) * drag,
                Colour = Colours[i % Colours.Count], Phase = _rng.Randf() * Mathf.Tau, Tight = _rng.RandfRange(0.3f, 0.42f),
            };
            _painter.Ribbons.Add(ribbon);
        }
        // a breath of smoke at the mouth
        var way = ahead.Length() < 1 ? Vector2.Up : ahead.Normalized();
        for (var i = 0; i < Effects.Few(12); i++)
            _painter.Bits.Add(new Bit
            {
                At = from, Drag = 6f, Life = _rng.RandfRange(0.2f, 0.4f),
                Velocity = way.Rotated(_rng.RandfRange(-0.5f, 0.5f)) * _rng.RandfRange(80, 380) * K,
                Colour = new Color(i % 2 == 0 ? "f4f0e6" : "c8c4bc"),
            });
        SetProcess(true);
    }

    /// <summary>The way covered in this step while the air slows it: exact, so a slow frame rate does not make a shot fall short.</summary>
    static Vector2 Slow(ref Vector2 velocity, float drag, float dt)
    {
        var kept = Mathf.Exp(-drag * dt);
        var way = velocity * (1 - kept) / drag;
        velocity *= kept;
        return way;
    }

    public override void _Process(double delta)
    {
        if (!Fired) { SetProcess(false); return; }
        var dt = (float)Math.Clamp(delta, 0.001, 0.05) * Speed;
        _age += dt;
        var ground = _ground - Position.Y - Art;
        var air = Math.Clamp(_age / 0.8f, 0f, 1f);           // once the shot is spent they sway as they sink
        foreach (var b in _painter.Bits)
        {
            if (b.At.Y >= ground && b.Velocity.Y >= 0) { b.At.Y = ground; b.Lies = true; continue; }
            if (b.Life <= 0) b.Velocity.Y += 300f * K * dt;
            b.At += Slow(ref b.Velocity, b.Drag, dt) + new Vector2(Mathf.Sin(_age * b.Pace * 0.5f + b.Phase) * 28f * K * air * dt, 0);
        }
        _painter.Bits.RemoveAll(b => b.Life > 0 && _age >= b.Life);
        foreach (var r in _painter.Ribbons)
        {
            r.Velocity.Y += 260f * K * dt;
            var step = Slow(ref r.Velocity, r.Drag, dt);
            var p = r.Points;
            p[0] += step;
            // the rest is pulled out of the mouth after the head, and sinks with it, swaying along its length
            for (var i = 1; i < p.Length; i++)
            {
                p[i] += new Vector2(Mathf.Sin(_age * 2.2f + r.Phase + i * 0.5f) * 16f * K * air, (62f + 18f * i / p.Length) * K * air) * dt;
                var d = p[i] - p[i - 1];
                var most = StreamerStep * Art;
                if (d.Length() > most) p[i] = p[i - 1] + d.Normalized() * most;
            }
            for (var i = 0; i < p.Length; i++) p[i].Y = Math.Min(p[i].Y, ground);
        }
        _painter.Age = _age;
        _painter.Alpha = Math.Clamp((LifeSeconds - _age) / FadeSeconds, 0f, 1f);
        if (_age >= LifeSeconds) { PutAway(); return; }
        _painter.QueueRedraw();
    }

    /// <summary>It is gone: faded, not fired after all, or she is hidden.</summary>
    public void PutAway()
    {
        Cancel();
        (Active, Fired) = (false, false);
        SetProcess(false);
        Hold();
        _painter.Clear();
        Size = IdleSize;
    }

    async void Reveal(int generation)
    {
        if (!await Settle(generation)) return;
        _painter.Visible = true;
        var s = (Vector2)Size;
        DisplayServer.WindowSetMousePassthrough(new[] { Vector2.Zero, new Vector2(s.X, 0), s, new Vector2(0, s.Y) }, GetWindowId());
    }

    sealed class Bit
    {
        public Vector2 At, Velocity;
        public Color Colour;
        public float Drag, Phase, Pace, Spin, Life; // Life > 0: smoke, gone at that age
        public int Shape;                           // which kind of paper (PaperBits)
        public bool Lies;
    }

    sealed class Ribbon
    {
        public Vector2[] Points = Array.Empty<Vector2>();
        public Vector2 Velocity;
        public Color Colour;
        public float Drag, Phase, Tight;            // Tight: how close together its curls are
    }

    sealed partial class Painter : Node2D
    {
        public readonly List<Bit> Bits = new();
        public readonly List<Ribbon> Ribbons = new();
        public float Alpha = 1f, Age;

        public void Clear()
        {
            Bits.Clear();
            Ribbons.Clear();
            (Alpha, Age) = (1f, 0f);
            QueueRedraw();
        }

        // whole art pixels only, nothing turned
        void Block(Vector2 at, float w, float h, Color c) =>
            DrawRect(new Rect2((at / Art).Floor() * Art, new Vector2(w, h) * Art), c);

        public override void _Draw()
        {
            foreach (var r in Ribbons)
            {
                var light = new Color(r.Colour, Alpha);
                var dark = new Color(r.Colour.Darkened(0.35f), Alpha);
                var shine = new Color(r.Colour.Lightened(0.4f), Alpha);
                var curl = 4.2f * Art * Math.Clamp((Age - 0.12f) / 0.7f, 0f, 1f);      // straight in flight, then it curls up in loops
                var last = new Vector2(float.NaN, 0f);                                 // (many steps land on the square just drawn)
                var along = 0f;                                                        // art px from the head
                for (var i = 1; i < r.Points.Length; i++)
                {
                    var (a, b) = (r.Points[i - 1], r.Points[i]);
                    var length = (b - a).Length();
                    if (length < 0.01f) continue;
                    var way = (b - a) / length;
                    var side = way.Orthogonal();
                    var steps = Math.Max(1, (int)(length / Art * 3));
                    for (var s = 0; s < steps; s++)
                    {
                        var f = (float)s / steps;
                        var phase = (along + f * length / Art) * r.Tight + r.Phase + Age * 1.5f;
                        var front = Mathf.Cos(phase) >= 0;                             // the loop's near half is broad and lit, its far half thin
                        var at = ((a.Lerp(b, f) + (side * Mathf.Sin(phase) + way * Mathf.Cos(phase)) * curl) / Art).Floor() * Art;
                        if (at == last) continue;
                        last = at;
                        Block(at, front ? 2 : 1, front ? 2 : 1, !front ? dark : Mathf.Cos(phase) > 0.8f ? shine : light);
                    }
                    along += length / Art;
                }
            }
            foreach (var b in Bits)
            {
                if (b.Life > 0)
                {
                    // a puff of smoke: round, swelling, then thinning away
                    var f = Age / b.Life;
                    var d = (int)Mathf.Round(3 + 4 * f);
                    var c = new Color(b.Colour, Alpha * Math.Clamp(1.4f - f, 0f, 1f));
                    var corner = b.At - new Vector2(d, d) / 2 * Art;
                    Block(corner + new Vector2(Art, 0), d - 2, 1, c);
                    Block(corner + new Vector2(0, Art), d, d - 2, c);
                    Block(corner + new Vector2(Art, (d - 1) * Art), d - 2, 1, c);
                    continue;
                }
                // lying down it is seen from low, nearly edge on
                if (b.Lies) PaperBits.Draw(this, b.At, Art, b.Shape is PaperBits.Strip or PaperBits.Curl ? PaperBits.Strip : PaperBits.Square, Mathf.Pi / 2, 1.2f, b.Colour, Alpha);
                else PaperBits.Draw(this, b.At, Art, b.Shape, b.Phase * 3 + Age * b.Spin, Age * b.Pace + b.Phase, b.Colour, Alpha);
            }
        }
    }
}
