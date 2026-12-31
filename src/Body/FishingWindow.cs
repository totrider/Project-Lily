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
        public Texture2D? Pond, Fist, Fish, Shadow;
        public GearArt.Tackle? Tackle;           // her rod, line and bobber
        public int Frame;                        // of those that move
        public Vector2 PondFoot;                 // the middle of the pond's bottom edge
        public Vector2 PondScale = Vector2.One;  // about its foot: it springs up out of a puddle and sinks back into one
        public float PondAlpha = 1f;
        public float RodScale = 1f, RodAlpha = 1f;      // about her fist
        public float LineOut = 1f;               // how much of the line is out of the rod's tip, and how big the bobber on it is
        public GearArt.BobLook? Bob;             // null = not shown
        public Vector2 BobAt;                    // in the air: its knot; else its point on the water
        public Vector2 Hand;                     // her fist, on the rod's grip
        public float Tilt, Bend;                 // the rod's angle, clockwise, and how far its tip is bent down (art px)
        public Vector2? LineEnd;                 // null = no line
        public float Slack;                      // how far the line hangs through (art px)
        public Vector2 FishAt;                   // the fish's middle
        public float FishTurn, FishScale = 1f;
        public float FishWag;                    // its tail, to one side (art px)
        public bool FishUpright;                 // drawn upright: its length is the picture's height
        public float? WaterAt;                   // what of the fish is below this is still in the water
        public Vector2 ShadowAt;                 // the dark shape that pulls under the water
        public bool ShadowRight;                 // which way it swims
        public Texture2D? Seat;                  // the bucket, once she was carried off from it (else it is in her own window)
        public Vector2 SeatFoot, SeatScale;
        public float SeatAlpha;
        public Rect2? Room;                      // let through as a whole while things fly about in it
    }

    readonly Painter _painter = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest, TextureRepeat = CanvasItem.TextureRepeatEnum.Enabled, Visible = false };
    bool _inUse;
    readonly FishSplash _splash = new();
    float _splashSpeed = 1f;

    /// <summary>True while a bite's splashes are going.</summary>
    public bool Splashing => _splash.Alive;

    public Scene Show { get; } = new();
    /// <summary>True from <see cref="Begin"/> to <see cref="Leave"/>.</summary>
    public bool InUse => _inUse;
    /// <summary>True while the pond sinks away: she has packed up, only the pond is still to be seen.</summary>
    public bool Leaving { get; private set; }
    /// <summary>True while the pond springs up or sinks away.</summary>
    public bool PondMoves => _pondTween != null;

    // seconds, width, height, how solid: a puddle spreads, springs up too tall, sits down a little too wide and is still...
    static readonly Pop.Key[] Coming =
        { new(0f, 0.3f, 0.04f, 0f), new(0.15f, 1.05f, 0.16f, 1f), new(0.35f, 0.93f, 1.15f, 1f), new(0.48f, 1.04f, 0.93f, 1f), new(0.6f, 1f, 1f, 1f) };
    // ...and it draws itself up, falls flat and is gone
    static readonly Pop.Key[] Going =
        { new(0f, 1f, 1f, 1f), new(0.12f, 0.95f, 1.1f, 1f), new(0.32f, 1.05f, 0.14f, 1f), new(0.46f, 0.3f, 0.04f, 0f) };
    static readonly Vector2 PondMost = new(1.05f, 1.15f);        // the most it stretches: what is let through has room for it
    // seconds, the rod's size, how much of the line is out, how solid the rod is: it grows out of her fist, then the bobber drops from its tip...
    static readonly Pop.Key[] TakenOut =
        { new(0f, 0.15f, 0f, 0f), new(0.16f, 1.1f, 0f, 1f), new(0.26f, 1f, 0.35f, 1f), new(0.4f, 1f, 1.12f, 1f), new(0.5f, 1f, 1f, 1f) };
    // ...and it is wound in before the rod goes back into her fist
    static readonly Pop.Key[] PutBack =
        { new(0f, 1f, 1f, 1f), new(0.18f, 1f, 0f, 1f), new(0.25f, 1.1f, 0f, 1f), new(0.4f, 0.15f, 0f, 0f) };
    const float RodMost = 1.1f;
    /// <summary>How long <see cref="PutRodAway"/> takes, seconds.</summary>
    public const float RodAwaySeconds = 0.4f;
    Tween? _pondTween, _rodTween, _seatTween;

    /// <summary>True while the rod and line come out of her hand or go back into it.</summary>
    public bool RodMoves => _rodTween != null;

    void MovePond(bool coming, float speed, Action then)
    {
        _pondTween?.Kill();
        _pondTween = Pop.Run(this, coming ? Coming : Going, coming ? null : (Show.PondScale.X, Show.PondScale.Y, Show.PondAlpha), speed,
            (x, y, alpha) => { (Show.PondScale, Show.PondAlpha) = (new Vector2(x, y), alpha); _painter.QueueRedraw(); }, () => { _pondTween = null; then(); });
    }

    void MoveRod(bool coming, float speed)
    {
        _rodTween?.Kill();
        _rodTween = Pop.Run(this, coming ? TakenOut : PutBack, coming ? null : (Show.RodScale, Show.LineOut, Show.RodAlpha), speed,
            (size, line, alpha) => { (Show.RodScale, Show.LineOut, Show.RodAlpha) = (size, line, alpha); _painter.QueueRedraw(); }, () => _rodTween = null);
    }

    void StopMoves()
    {
        _pondTween?.Kill();
        _rodTween?.Kill();
        _seatTween?.Kill();
        (_pondTween, _rodTween, _seatTween) = (null, null, null);
        Show.Seat = null;
    }

    /// <summary>She winds the line in and the rod goes back into her hand; the pond stays until <see cref="Leave"/>.</summary>
    public void PutRodAway(float speed = 1f)
    {
        if (!_inUse || !_painter.Visible) return;
        MoveRod(false, speed);
        Region();
    }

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

    /// <summary>It comes out of the water: one bigger splash, and then no more.</summary>
    public void EndSplash(float strength = 1.5f) => _splash.Yank(strength);

    /// <summary>The bite's splashes follow what pulls on the line (art px beside the float's place).</summary>
    public void MoveSplash(float x) => _splash.X = x;

    /// <summary>One splash by itself: something falls into the water at <paramref name="at"/>.</summary>
    public void Plop(Vector2 at, FishSplash.Style style, float strength, float speed)
    {
        if (!_inUse) return;
        if (!_splash.Alive) _painter.SplashAt = at;
        _splash.X = (at.X - _painter.SplashAt.X) / Art;
        _splashSpeed = speed;
        _splash.Plop(style, strength);
        SetProcess(true);
    }

    /// <summary>A drop falls off the catch.</summary>
    public void Drip(Vector2 at)
    {
        if (!_inUse) return;
        _splash.Drip((at - _painter.SplashAt) / Art);
        SetProcess(true);
    }

    // only while something is in the air; all of it stays inside the pond's box, so the region need not follow
    public override void _Process(double delta)
    {
        _splash.Step((float)delta * _splashSpeed);
        _painter.QueueRedraw();
        if (!_splash.Alive) SetProcess(false);
    }

    static float Art => BodySprite.ArtScale;

    /// <summary>Where the line leaves the rod (her window's pixels, facing left).</summary>
    public Vector2 Tip => TipOf(Show);
    /// <summary>The same as it is drawn, while the rod grows out of her fist.</summary>
    static Vector2 TipShown(Scene s) => s.Hand + (TipOf(s) - s.Hand) * s.RodScale;
    static Vector2 TipOf(Scene s) => s.Tackle is { } t ? t.TipFrom(s.Hand / Art, s.Tilt, s.Bend) * Art : s.Hand;

    /// <summary>Opens over <paramref name="box"/> (desktop px); her window is at <paramref name="her"/>.</summary>
    public void Begin(Rect2I box, Vector2I her, int herWidth, bool facingRight, float speed = 1f)
    {
        StopMoves();
        Leaving = false;
        (Show.PondAlpha, Show.RodAlpha, Show.RodScale, Show.LineOut) = (0f, 0f, 0f, 0f);
        var generation = Restart();
        _inUse = true;
        Hold();
        _painter.Visible = false;
        var cut = Fit(box);
        Position = cut.Position;
        Size = cut.Size;
        (_painter.Origin, _painter.Width, _painter.Mirrored) = ((Vector2)(her - cut.Position), herWidth, facingRight);
        _painter.Scene = Show;
        Reveal(generation, speed);
    }

    async void Reveal(int generation, float speed)
    {
        if (await Settle(generation)) Appear(speed);
    }

    /// <summary>All of it comes into view and the pond springs up. (The self-test calls it: without graphics no picture is ever shown.)</summary>
    public void Appear(float speed = 1f)
    {
        if (!_inUse || _painter.Visible) return;
        _painter.Visible = true;
        MousePassthrough = false;
        MovePond(true, speed, Redraw);
        MoveRod(true, speed);
        Redraw();
        Revealed?.Invoke();
    }

    /// <summary>She is done, or was cut short: the pond sinks away where it is, and so does the rod if she still had it out; a catch is gone at once.</summary>
    public void Leave(float speed = 1f)
    {
        if (!_inUse) return;
        if (!_painter.Visible || Show.Pond == null) { PutAway(); return; }       // it never came into view
        _inUse = false;
        Leaving = true;
        MousePassthrough = true;
        _splash.Clear();
        SetProcess(false);
        if (Show.RodAlpha > 0f)
        {
            (Show.Fist, Show.Fish, Show.Shadow, Show.Room, Show.WaterAt) = (null, null, null, null, null);
            MoveRod(false, speed);
        }
        else ClearHers();
        MovePond(false, speed, PutAway);
        Region();
    }

    /// <summary>She was carried off from her bucket: it sinks away here with the pond. Call after <see cref="Leave"/>.</summary>
    public void LeaveSeat(Texture2D picture, Vector2 foot, float speed)
    {
        if (!Leaving) return;
        (Show.Seat, Show.SeatFoot) = (picture, foot);
        _seatTween = Pop.Run(this, BodySprite.SeatGoes, null, speed, (x, y, alpha) =>
        {
            (Show.SeatScale, Show.SeatAlpha) = (new Vector2(x, y), alpha);
            _painter.QueueRedraw();
        }, () => (_seatTween, Show.Seat) = (null, null));
        Region();
    }

    void ClearHers() => (Show.Tackle, Show.Fist, Show.Fish, Show.LineEnd, Show.Bob, Show.Shadow, Show.Room, Show.WaterAt) = (null, null, null, null, null, null, null, null);

    /// <summary>All of it is gone at once.</summary>
    public void PutAway()
    {
        if (!_inUse && !Leaving) return;
        _inUse = Leaving = false;
        StopMoves();
        Cancel();
        Hold();
        _splash.Clear();
        SetProcess(false);
        MousePassthrough = true;
        _painter.Visible = false;
        ClearHers();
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
            var size = pond.GetSize() * Art * (PondMoves ? PondMost : Vector2.One);
            Box(Show.PondFoot - new Vector2(size.X / 2, size.Y), Show.PondFoot + new Vector2(size.X / 2, 0));
        }
        if (Show.Tackle is { } tackle)
        {
            // every corner of the rod's picture, with room for its bend
            var rod = tackle.Rod;
            foreach (var corner in new[] { Vector2.Zero, new Vector2(rod.Size.X, 0), rod.Size, new Vector2(0, rod.Size.Y) })
            {
                var at = Show.Hand + ((corner - rod.Grip) * Art * (RodMoves ? RodMost : 1f)).Rotated(Show.Tilt);
                Box(at, at);
            }
            Box(Tip, Tip);
            if (Show.Bob is { } look) Box(Show.BobAt - BobPivot(tackle.Bobber, look) * Art, Show.BobAt + (tackle.Bobber.Size - BobPivot(tackle.Bobber, look)) * Art);
        }
        if (Show.Seat is { } seat)
        {
            var size = seat.GetSize() * Art * new Vector2(1.25f, 1.15f);
            Box(Show.SeatFoot - new Vector2(size.X / 2, size.Y), Show.SeatFoot + new Vector2(size.X / 2, 0));
        }
        if (Show.Room is { } free) Box(free.Position, free.End);
        if (Show.LineEnd is { } end) Box(end, end);
        if (Show.Fish is { } fish)
        {
            var half = Vector2.One * (Math.Max(fish.GetWidth(), fish.GetHeight()) / 2f * Art * Show.FishScale);
            Box(Show.FishAt - half, Show.FishAt + half);
        }
        if (points.Count < 3) return;
        DisplayServer.WindowSetMousePassthrough(Geometry2D.ConvexHull(points.ToArray()), GetWindowId());
    }

    /// <summary>A place on the line, 0 = its far end .. 1 = the rod's tip, hanging through by <paramref name="slack"/> in the middle (art px).</summary>
    public static Vector2 OnLine(Vector2 end, Vector2 tip, float slack, float f) => end.Lerp(tip, f) + new Vector2(0, slack * 4f * f * (1f - f));

    static Vector2 BobPivot(GearArt.Bobber bob, GearArt.BobLook look) => look == GearArt.BobLook.Air ? bob.Ties[0] : bob.Water;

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

        /// <summary>Something that stands on the ground, stretched about the middle of its bottom edge.</summary>
        void Standing(Texture2D? picture, Vector2 foot, Vector2 scale, float alpha)
        {
            if (picture == null || alpha <= 0f) return;
            DrawSetTransform(At(foot).Round(), 0f, new Vector2(Mirrored ? -Art : Art, Art) * scale);
            DrawTexture(picture, new Vector2(-picture.GetWidth() / 2f, -picture.GetHeight()), new Color(1, 1, 1, alpha));
            DrawSetTransform(Vector2.Zero);
        }

        /// <summary>The fish: in slices while its tail wags or part of it is still under water.</summary>
        void Catch(Texture2D fish, Scene s)
        {
            var size = fish.GetSize();
            if (s.FishWag == 0f && s.WaterAt == null) { Put(fish, s.FishAt, size / 2f, s.FishTurn, s.FishScale); return; }
            var scale = Art * s.FishScale;
            var turn = Mirrored ? -s.FishTurn : s.FishTurn;
            DrawSetTransform(At(s.FishAt).Round(), turn, new Vector2(Mirrored ? -scale : scale, scale));
            var slices = (int)(s.FishUpright ? size.Y : size.X);
            for (var i = 0; i < slices; i++)
            {
                var along = i / (float)slices;
                var aside = Mathf.Round(s.FishWag * along * along);
                var part = s.FishUpright ? new Rect2(0, i, size.X, 1) : new Rect2(i, 0, 1, size.Y);
                var at = new Rect2(part.Position - size / 2f + (s.FishUpright ? new Vector2(aside, 0) : new Vector2(0, aside)), part.Size);
                if (s.WaterAt is { } water && s.FishAt.Y + (at.GetCenter() * scale).Rotated(s.FishTurn).Y > water) continue;
                DrawTextureRectRegion(fish, at, part);
            }
            DrawSetTransform(Vector2.Zero);
        }

        /// <summary>Her rod, bent column by column toward the pull.</summary>
        void Rod(GearArt.Rod rod, Scene s)
        {
            DrawSetTransform(At(s.Hand).Round(), Mirrored ? -s.Tilt : s.Tilt, new Vector2(Mirrored ? -Art : Art, Art) * s.RodScale);
            var tone = new Color(1, 1, 1, s.RodAlpha);
            var from = rod.Region(s.Frame);
            for (int x = 0, next; x < rod.Size.X; x = next)
            {
                var sag = rod.Sag(x + 0.5f, s.Bend);
                for (next = x + 1; next < rod.Size.X && rod.Sag(next + 0.5f, s.Bend) == sag;) next++;
                var size = new Vector2(next - x, rod.Size.Y);
                DrawTextureRectRegion(rod.Sheet, new Rect2(new Vector2(x, sag) - rod.Grip, size), new Rect2(from.Position + new Vector2(x, 0), size), tone);
            }
            DrawSetTransform(Vector2.Zero);
        }

        readonly Vector2[] _path = new Vector2[13], _quad = new Vector2[4], _uv = new Vector2[4];
        static readonly Color[] _white = { Colors.White, Colors.White, Colors.White, Colors.White };

        /// <summary>The line: a ribbon of its strip, hanging through if it is slack. The pattern starts at its far end, so it is wound in at the rod.</summary>
        void Line(GearArt.Strip strip, Vector2 end, Vector2 tip, float slack, int frame)
        {
            var steps = slack > 0.5f ? _path.Length - 1 : 1;
            for (var i = 0; i <= steps; i++)
            {
                _path[i] = At(OnLine(end / Art, tip / Art, slack, i / (float)steps) * Art);
            }
            Vector2 Side(int i)
            {
                var along = _path[Math.Min(i + 1, steps)] - _path[Math.Max(i - 1, 0)];
                return along.LengthSquared() < 0.01f ? new Vector2(0, 1) : along.Normalized().Orthogonal();
            }
            var half = strip.Rows * Art / 2f;
            float v0 = frame % strip.Frames / (float)strip.Frames, v1 = v0 + 1f / strip.Frames, gone = 0f;
            for (var i = 0; i < steps; i++)
            {
                var length = _path[i].DistanceTo(_path[i + 1]);
                if (length < 0.01f) continue;
                float u0 = gone / (strip.Period * Art), u1 = (gone + length) / (strip.Period * Art);
                Vector2 a = Side(i) * half, b = Side(i + 1) * half;
                (_quad[0], _quad[1], _quad[2], _quad[3]) = (_path[i] + a, _path[i + 1] + b, _path[i + 1] - b, _path[i] - a);
                (_uv[0], _uv[1], _uv[2], _uv[3]) = (new(u0, v0), new(u1, v0), new(u1, v1), new(u0, v1));
                DrawPrimitive(_quad, _white, _uv, strip.Sheet);
                gone += length;
            }
        }

        public override void _Draw()
        {
            if (Scene is not { } s) return;
            Standing(s.Seat, s.SeatFoot, s.SeatScale, s.SeatAlpha);
            Standing(s.Pond, s.PondFoot, s.PondScale, s.PondAlpha);
            if (s.Shadow is { } shadow)
            {
                // the pictures face left
                DrawSetTransform(At(s.ShadowAt).Round(), 0f, new Vector2(Mirrored != s.ShadowRight ? -Art : Art, Art * 0.5f));
                DrawTexture(shadow, -shadow.GetSize() / 2f, new Color(0.02f, 0.05f, 0.12f, 0.42f));
                DrawSetTransform(Vector2.Zero);
            }
            if (s.Tackle is { } tackle && s.LineOut > 0.01f)
            {
                var tip = TipShown(s);
                if (s.LineEnd is { } end) Line(tackle.Line, tip.Lerp(end, s.LineOut), tip, s.Slack * s.LineOut, s.Frame);
                if (s.Bob is { } look)
                {
                    var from = tackle.Bobber.Region(look, s.Frame);
                    DrawSetTransform(At(tip.Lerp(s.BobAt, s.LineOut)).Round(), 0f, new Vector2(Mirrored ? -Art : Art, Art) * Math.Min(1f, s.LineOut * 1.5f));
                    DrawTextureRectRegion(tackle.Bobber.Sheet, new Rect2(-BobPivot(tackle.Bobber, look), from.Size), from);
                    DrawSetTransform(Vector2.Zero);
                }
            }
            Splash?.Draw((corner, size, colour) =>
            {
                var a = At(SplashAt + corner * Art);
                var b = At(SplashAt + (corner + size) * Art);
                DrawRect(new Rect2(a, b - a).Abs(), colour);
            });
            if (s.Fish is { } fish) Catch(fish, s);
            if (s.Tackle is { } held && s.RodAlpha > 0f) Rod(held.Rod, s);
            if (s.Fist is { } fist) Put(fist, s.Hand, fist.GetSize() / 2f);
        }
    }
}
