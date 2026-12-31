using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The hunting trap and everything about it (BodyController.Hunt.cs moves it): the crate on its stick, the sign, the string, the
/// bush she hides behind, the shadow that comes for the bait and what is under the crate afterwards. One window over that stretch
/// of ground, under the rules of <see cref="OverlayWindow"/>; places are desktop pixels. Only a skyline round what is drawn is let
/// through. A click on the crate reaches <see cref="Clicked"/>. Frame by frame only while leaves or dust are in the air.
/// </summary>
public partial class HuntWindow : OverlayWindow
{
    protected override bool CatchesClicks => true;
    /// <summary>A picture with the middle of its bottom edge (or <see cref="Pivot"/>, art px) at <see cref="Foot"/>.</summary>
    public sealed class Thing
    {
        public Texture2D? Picture;
        public Vector2 Foot;
        public Vector2? Pivot;
        public Vector2 Scale = Vector2.One;
        public float Alpha = 1f;
        public bool Mirrored;
    }

    public readonly Thing Sign = new(), Bait = new(), Shadow = new(), Crate = new(), Bush = new(), Loot = new();
    /// <summary>The string from the stick to her end of it; null = none. Taut = pulled tight.</summary>
    public (Vector2 From, Vector2 To)? Cord;
    public bool Taut;

    readonly Painter _painter = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
    readonly List<Bit> _bits = new();
    bool _inUse;

    struct Bit { public Vector2 At, Speed; public float Age, Life, Size, Fall; public Color Tone; }

    public bool InUse => _inUse;
    public int Bits => _bits.Count;
    public event Action? Clicked, Revealed;

    static readonly Color Thread = new("e8d6a0");
    static readonly Color[] Dust = { new("f4ead2"), new("d8c8a8"), new("b8a684") };
    static readonly Color[] Leaves = { new("8fd84a"), new("4e9e36"), new("2f7a34") };
    static readonly Color[] Gloom = { new("1b1428"), new("2c2240"), new("120d1c") };
    static float Art => BodySprite.ArtScale;

    public HuntWindow()
    {
        AddChild(_painter);
        _painter.Owner_ = this;
    }

    public override void _Ready()
    {
        base._Ready();
        SetProcess(false);
    }

    IEnumerable<Thing> Things()
    {
        yield return Sign;
        yield return Shadow;
        yield return Crate;
        yield return Bait;
        yield return Bush;
        yield return Loot;
    }

    /// <summary>Opens over <paramref name="box"/> (desktop px) with nothing in it yet.</summary>
    public void Begin(Rect2I box)
    {
        var generation = Restart();
        _inUse = true;
        Hold();
        _painter.Visible = false;
        Clear();
        var cut = Fit(box);
        Position = cut.Position;
        Size = cut.Size;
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

    void Clear()
    {
        foreach (var t in Things()) (t.Picture, t.Scale, t.Alpha) = (null, Vector2.One, 1f);
        (Cord, Taut) = (null, false);
        _bits.Clear();
        SetProcess(false);
    }

    public void PutAway()
    {
        if (!_inUse) return;
        _inUse = false;
        Cancel();
        Hold();
        Clear();
        MousePassthrough = true;
        _painter.Visible = false;
        Size = IdleSize;
    }

    /// <summary>Bits fly up from <paramref name="at"/>: "dust", "leaves" or "gloom" (what is left of a shadow).</summary>
    public void Puff(Vector2 at, string kind, int count, float wide = 20f)
    {
        if (!_inUse) return;
        var tones = kind == "leaves" ? Leaves : kind == "gloom" ? Gloom : Dust;
        for (var i = 0; i < Effects.Few(count); i++)
        {
            var side = (float)GD.RandRange(-1.0, 1.0);
            _bits.Add(new Bit
            {
                At = at + new Vector2(side * wide * Art, (float)GD.RandRange(-6.0, 0.0) * Art),
                Speed = new Vector2(side * 34f, (float)(kind == "leaves" ? GD.RandRange(-85.0, -35.0) : GD.RandRange(-34.0, -8.0))) * Art,
                Life = (float)GD.RandRange(0.4, 0.9),
                Size = kind == "leaves" ? 2 : GD.RandRange(2, 5),
                Fall = kind == "leaves" ? 190f * Art : 0f,
                Tone = tones[GD.RandRange(0, tones.Length - 1)],
            });
        }
        SetProcess(true);
    }

    public override void _Process(double delta)
    {
        var dt = (float)Math.Min(delta, 0.05);
        for (var i = _bits.Count - 1; i >= 0; i--)
        {
            var b = _bits[i];
            b.Age += dt;
            if (b.Age >= b.Life) { _bits.RemoveAt(i); continue; }
            b.Speed.Y += b.Fall * dt;
            if (b.Fall == 0) b.Speed *= MathF.Exp(-3f * dt);
            b.At += b.Speed * dt;
            _bits[i] = b;
        }
        if (_bits.Count == 0) SetProcess(false);
        Redraw();
    }

    public void Redraw()
    {
        if (!_inUse) return;
        _painter.QueueRedraw();
        if (_painter.Visible) Region();
    }

    static Rect2 BoxOf(Thing t)
    {
        var size = t.Picture!.GetSize();
        var pivot = t.Pivot ?? new Vector2(size.X / 2f, size.Y);
        var s = t.Scale * Art;
        var left = t.Mirrored ? size.X - pivot.X : pivot.X;
        return new Rect2(t.Foot - new Vector2(left, pivot.Y) * s, size * s);
    }

    /// <summary>The crate as it stands (desktop px).</summary>
    public Rect2 CrateBox => Crate.Picture == null ? new Rect2() : BoxOf(Crate);

    /// <summary>A skyline: over any place as high as the highest thing there, and a thin strip along the ground between them.</summary>
    void Region()
    {
        var boxes = new List<Rect2>();
        foreach (var t in Things())
            if (t.Picture != null && t.Alpha > 0.01f) boxes.Add(BoxOf(t).Grow(3 * Art));
        if (Cord is { } c) boxes.Add(new Rect2(c.From, Vector2.Zero).Expand(c.To).Grow(3 * Art));
        foreach (var b in _bits) boxes.Add(new Rect2(b.At, Vector2.Zero).Grow(6 * Art));
        if (boxes.Count == 0) { Hold(); return; }
        var edges = new SortedSet<float>();
        foreach (var b in boxes) { edges.Add(b.Position.X); edges.Add(b.End.X); }
        var cuts = new List<float>(edges);
        var bottom = float.MinValue;
        foreach (var b in boxes) bottom = Math.Max(bottom, b.End.Y);
        var points = new List<Vector2> { new(cuts[0], bottom) };
        for (var i = 0; i + 1 < cuts.Count; i++)
        {
            var middle = (cuts[i] + cuts[i + 1]) / 2f;
            var top = bottom - 2;
            foreach (var b in boxes) if (middle >= b.Position.X && middle <= b.End.X) top = Math.Min(top, b.Position.Y);
            points.Add(new Vector2(cuts[i], top));
            points.Add(new Vector2(cuts[i + 1], top));
        }
        points.Add(new Vector2(cuts[^1], bottom));
        for (var i = 0; i < points.Count; i++) points[i] -= (Vector2)Position;
        DisplayServer.WindowSetMousePassthrough(points.ToArray(), GetWindowId());
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true } click && CrateBox.Grow(8 * Art).HasPoint(click.Position + (Vector2)Position)) Click();
    }

    /// <summary>One click on the crate (the mouse, or a test).</summary>
    public void Click()
    {
        if (_inUse && Crate.Picture != null) Clicked?.Invoke();
    }

    sealed partial class Painter : Node2D
    {
        public HuntWindow? Owner_;

        void Put(Thing t)
        {
            if (t.Picture is not { } picture || t.Alpha <= 0.01f) return;
            var size = picture.GetSize();
            var s = t.Scale * Art;
            DrawSetTransform((t.Foot - Owner_!.Position).Round(), 0f, new Vector2(t.Mirrored ? -s.X : s.X, s.Y));
            DrawTexture(picture, -(t.Pivot ?? new Vector2(size.X / 2f, size.Y)), new Color(1, 1, 1, t.Alpha));
            DrawSetTransform(Vector2.Zero);
        }

        public override void _Draw()
        {
            if (Owner_ is not { } w) return;
            Put(w.Sign);
            Put(w.Shadow);
            Put(w.Crate);
            Put(w.Bait);
            if (w.Cord is { } cord)
            {
                var (a, b) = (cord.From - w.Position, cord.To - w.Position);
                var steps = (int)Math.Max(1, Math.Abs(b.X - a.X) / Art);
                for (var i = 0; i <= steps; i++)
                {
                    var f = i / (float)steps;
                    var p = a.Lerp(b, f);
                    if (!w.Taut) p.Y = Math.Min(Math.Max(a.Y, b.Y), p.Y + Mathf.Sin(f * Mathf.Pi) * Math.Abs(b.Y - a.Y) * 0.9f);
                    DrawRect(new Rect2((p / Art).Floor() * Art, Vector2.One * Art), Thread);
                }
            }
            Put(w.Bush);
            Put(w.Loot);
            foreach (var b in w._bits)
            {
                var side = Math.Max(1f, Mathf.Round(b.Size * (1f - 0.6f * b.Age / b.Life))) * Art;
                DrawRect(new Rect2(((b.At - w.Position) / Art).Floor() * Art - Vector2.One * side / 2f, Vector2.One * side), b.Tone);
            }
        }
    }
}
