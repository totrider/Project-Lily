using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The pond, the float, the line, the rod and her fist on it: one click-through window in front of her while she fishes
/// (BodyController.Fish.cs), under the rules of <see cref="OverlayWindow"/>. Everything is given in her own window's pixels
/// as if she faced left; this window mirrors it when she faces right. Only the outline around what is drawn is let through,
/// so a click on the pond or near the float reaches it (<see cref="Clicked"/>).
/// </summary>
public partial class FishingWindow : OverlayWindow
{
    protected override bool CatchesClicks => true;
    /// <summary>What to show now (her window's pixels, facing left). Null pictures and points are left out.</summary>
    public sealed class Scene
    {
        public Texture2D? Pond, Float, Rod, Fist, Fish;
        public Vector2 PondFoot;                 // the middle of the pond's bottom edge
        public Vector2 FloatAt;                  // where the line meets the float
        public Vector2 Hand;                     // her fist, on the rod's grip
        public float Tilt;                       // the rod's angle, clockwise
        public Vector2? LineEnd;                 // null = no line
        public Vector2 FishAt;                   // the fish's middle
        public float FishTurn, FishScale = 1f;
    }

    public static readonly Vector2 RodGrip = new(52, 12), RodTip = new(1.5f, 2.5f);     // the rod picture's (lily_fishing.py)
    static readonly Color Thread = new("f2e2b4");

    readonly Painter _painter = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
    bool _inUse;
    readonly FishSplash _splash = new();
    float _splashSpeed = 1f;

    /// <summary>True while a bite's splashes are going.</summary>
    public bool Splashing => _splash.Alive;

    public Scene Show { get; } = new();
    /// <summary>True from <see cref="Begin"/> to <see cref="PutAway"/>.</summary>
    public bool InUse => _inUse;
    public event Action? Clicked, Revealed;

    public FishingWindow()
    {
        AddChild(_painter);
        _painter.Splash = _splash;
    }

    public override void _Ready()
    {
        base._Ready();
        SetProcess(false);
    }

    /// <summary>The water stirs where the float went under (her window's pixels), until <see cref="EndSplash"/>.</summary>
    public void BeginSplash(Vector2 at, FishSplash.Style style, float speed)
    {
        if (!_inUse) return;
        _painter.SplashAt = at;
        _splashSpeed = speed;
        _splash.Begin(style);
        SetProcess(true);
        _painter.QueueRedraw();
    }

    public void EndSplash() => _splash.Yank();

    // only while something is in the air; all of it stays inside the pond's box, so the region need not follow
    public override void _Process(double delta)
    {
        _splash.Step((float)delta * _splashSpeed);
        _painter.QueueRedraw();
        if (!_splash.Alive) SetProcess(false);
    }

    static float Art => BodySprite.ArtScale;

    /// <summary>Where the line leaves the rod (her window's pixels, facing left).</summary>
    public Vector2 Tip => Show.Hand + ((RodTip - RodGrip) * Art).Rotated(Show.Tilt);

    /// <summary>Opens over <paramref name="box"/> (desktop px); her window is at <paramref name="her"/>.</summary>
    public void Begin(Rect2I box, Vector2I her, int herWidth, bool facingRight)
    {
        var generation = Restart();
        _inUse = true;
        Hold();
        _painter.Visible = false;
        var cut = Fit(box);
        Position = cut.Position;
        Size = cut.Size;
        (_painter.Origin, _painter.Width, _painter.Mirrored) = ((Vector2)(her - cut.Position), herWidth, facingRight);
        _painter.Scene = Show;
        Reveal(generation);
    }

    async void Reveal(int generation)
    {
        if (!await Settle(generation)) return;
        _painter.Visible = true;
        MousePassthrough = false;
        Redraw();
        Revealed?.Invoke();
    }

    public void PutAway()
    {
        if (!_inUse) return;
        _inUse = false;
        Cancel();
        Hold();
        _splash.Clear();
        SetProcess(false);
        MousePassthrough = true;
        _painter.Visible = false;
        (Show.Fish, Show.LineEnd) = (null, null);
        Size = IdleSize;
    }

    public void Redraw()
    {
        if (!_inUse) return;
        _painter.QueueRedraw();
        if (_painter.Visible) Region();
    }

    /// <summary>The outline round everything drawn: what a window lets through is also what can be seen of it.</summary>
    void Region()
    {
        var points = new List<Vector2>();
        void Box(Vector2 a, Vector2 b)
        {
            var pad = new Vector2(3, 3) * Art;
            var min = new Vector2(Math.Min(a.X, b.X), Math.Min(a.Y, b.Y)) - pad;
            var max = new Vector2(Math.Max(a.X, b.X), Math.Max(a.Y, b.Y)) + pad;
            points.Add(_painter.At(min));
            points.Add(_painter.At(new Vector2(max.X, min.Y)));
            points.Add(_painter.At(max));
            points.Add(_painter.At(new Vector2(min.X, max.Y)));
        }
        if (Show.Pond is { } pond)
        {
            var size = pond.GetSize() * Art;
            Box(Show.PondFoot - new Vector2(size.X / 2, size.Y), Show.PondFoot + new Vector2(size.X / 2, 0));
        }
        if (Show.Rod != null) { Box(Show.Hand, Tip); }
        if (Show.LineEnd is { } end) Box(end, end);
        if (Show.Fish is { } fish)
        {
            var half = Vector2.One * (Math.Max(fish.GetWidth(), fish.GetHeight()) / 2f * Art * Show.FishScale);
            Box(Show.FishAt - half, Show.FishAt + half);
        }
        if (points.Count < 3) return;
        DisplayServer.WindowSetMousePassthrough(Geometry2D.ConvexHull(points.ToArray()), GetWindowId());
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) Click();
    }

    /// <summary>One click on it (the mouse, or a test).</summary>
    public void Click()
    {
        if (_inUse) Clicked?.Invoke();
    }

    sealed partial class Painter : Node2D
    {
        public Scene? Scene;
        public Vector2 Origin;                  // her window's corner, in this window
        public float Width;
        public bool Mirrored;
        public FishSplash? Splash;
        public Vector2 SplashAt;                // her window's pixels, facing left

        /// <summary>A point of her window (facing left) in this window.</summary>
        public Vector2 At(Vector2 p) => Origin + new Vector2(Mirrored ? Width - p.X : p.X, p.Y);

        /// <summary>A picture with its point <paramref name="pivot"/> at <paramref name="at"/>, turned and mirrored with her.</summary>
        void Put(Texture2D picture, Vector2 at, Vector2 pivot, float angle = 0f, float scale = 1f)
        {
            var s = Art * scale;
            DrawSetTransform(At(at).Round(), Mirrored ? -angle : angle, new Vector2(Mirrored ? -s : s, s));
            DrawTexture(picture, -pivot);
            DrawSetTransform(Vector2.Zero);
        }

        /// <summary>A line one art pixel thick, in blocks, so it looks like the rest of her art.</summary>
        void Thin(Vector2 from, Vector2 to)
        {
            var a = At(from);
            var b = At(to);
            var steps = (int)Math.Max(1, Math.Max(Math.Abs(b.X - a.X), Math.Abs(b.Y - a.Y)) / Art);
            for (var i = 0; i <= steps; i++)
            {
                var p = a.Lerp(b, i / (float)steps);
                DrawRect(new Rect2((p - Vector2.One * (Art / 2)).Round(), Vector2.One * Art), Thread);
            }
        }

        public override void _Draw()
        {
            if (Scene is not { } s) return;
            if (s.Pond is { } pond) Put(pond, s.PondFoot, new Vector2(pond.GetWidth() / 2f, pond.GetHeight()));
            var tip = s.Hand + ((RodTip - RodGrip) * Art).Rotated(s.Tilt);
            if (s.LineEnd is { } end) Thin(tip, end);
            if (s.Float is { } bob) Put(bob, s.FloatAt, new Vector2(bob.GetWidth() / 2f, bob.GetHeight() / 2f));
            Splash?.Draw((corner, size, colour) =>
            {
                var a = At(SplashAt + corner * Art);
                var b = At(SplashAt + (corner + size) * Art);
                DrawRect(new Rect2(a, b - a).Abs(), colour);
            });
            if (s.Fish is { } fish) Put(fish, s.FishAt, fish.GetSize() / 2f, s.FishTurn, s.FishScale);
            if (s.Rod is { } rod) Put(rod, s.Hand, RodGrip, s.Tilt);
            if (s.Fist is { } fist) Put(fist, s.Hand, fist.GetSize() / 2f);
        }
    }
}
