using System;
using Godot;

namespace Lily.Body;

/// <summary>
/// The weapon in her hands, outside her own window (a great sword's arc is far bigger than that): the weapon's picture turned
/// about her fist, what hangs from it (<see cref="HangChain"/>), and her near arm once more on top, so that her hand lies over
/// the grip. One click-through window in front of her; she stands still while she holds a weapon, so the two cannot drift apart.
/// It follows the window region rule exactly like the claw line's window (see HookWindow): shown once, tiny, and never hidden;
/// held (a tiny region) while unused and after every move or resize; drawn empty a few frames before anything is let through;
/// and what is let through is a box around the weapon as it is now and as it was a frame ago, never the whole window.
/// </summary>
public partial class WeaponWindow : Window
{
    static readonly Vector2[] HeldRegion = { new(0, 0), new(2, 0), new(0, 2) };
    static readonly Vector2I IdleSize = new(8, 8);
    const int DrawnFrames = 3;
    const float Pad = 28f;

    readonly Node2D _content = new() { Visible = false };
    readonly Node2D _frame = new();               // her frame's pixels (as drawn facing left), mirrored with her
    readonly Sprite2D _weapon, _upper, _fore;
    readonly HangChain _chain;
    int _generation;
    bool _hasPose, _hangs;
    Vector2 _grip, _hangAt;
    Rect2 _box, _before;

    public WeaponWindow(int pixel)
    {
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unfocusable = true;
        MousePassthrough = true;
        Size = IdleSize;
        AddChild(_content);
        _content.AddChild(_frame);
        Sprite2D Part() { var s = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest }; _frame.AddChild(s); return s; }
        _weapon = Part();
        _chain = new HangChain { Pixel = pixel, Visible = false };
        _content.AddChild(_chain);                // in the window's own pixels: it hangs down whichever way she faces
        var arms = new Node2D();
        _content.AddChild(arms);                  // over the weapon and what hangs from it
        _armFrame = new Node2D();
        arms.AddChild(_armFrame);
        _upper = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        _fore = new Sprite2D { Centered = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        _armFrame.AddChild(_upper);
        _armFrame.AddChild(_fore);
    }

    readonly Node2D _armFrame;

    /// <summary>Call once, after adding it to the tree: the window is shown (tiny, held) and stays shown for good.</summary>
    public void Open(Vector2I at)
    {
        Position = at;
        Size = IdleSize;
        Visible = true;
        Hold();
    }

    /// <summary>True from <see cref="Begin"/> to <see cref="End"/>.</summary>
    public bool Active { get; private set; }
    /// <summary>True once the window has drawn itself empty at its new place and lets the weapon through.</summary>
    public bool Ready { get; private set; }
    /// <summary>What hangs from the weapon (for the self-test).</summary>
    public HangChain Chain => _chain;
    /// <summary>The weapon's angle (radians, as drawn facing left), how see-through and how big it is right now.</summary>
    public float Angle => _weapon.Rotation;
    public float Alpha => _weapon.Modulate.A;
    public float Scale => _weapon.Scale.X;
    /// <summary>The box (desktop px) that is let through right now; empty while held.</summary>
    public Rect2 Showing { get; private set; }
    /// <summary>The weapon's four corners, desktop px (for the self-test: all of it must lie inside the window).</summary>
    public Vector2[] Corners()
    {
        if (_weapon.Texture == null) return Array.Empty<Vector2>();
        var size = _weapon.Texture.GetSize();
        var t = _frame.Transform * _weapon.Transform;
        var o = (Vector2)Position;
        return new[] { o + t * (-_grip), o + t * (new Vector2(size.X, 0) - _grip), o + t * (size - _grip), o + t * (new Vector2(0, size.Y) - _grip) };
    }

    void Hold()
    {
        Showing = default;
        DisplayServer.WindowSetMousePassthrough(HeldRegion, GetWindowId());
    }

    /// <summary>
    /// Puts the window over <paramref name="box"/> (desktop px; everything until <see cref="End"/> must lie inside it) and takes
    /// a weapon: its picture, where her fist closes round it, and what hangs from it (null = nothing). It shows a few drawn
    /// frames later.
    /// </summary>
    public async void Begin(Rect2I box, Texture2D picture, Vector2 grip, (Texture2D Charm, Vector2 At, Vector2 Top, int Links, string Kind, Color[] Tones)? hang)
    {
        var generation = ++_generation;
        Active = true;
        Ready = false;
        _hasPose = false;
        Hold();
        _content.Visible = false;
        _weapon.Texture = picture;
        _weapon.Offset = -grip;
        _grip = grip;
        _chain.Clear();
        _hangs = hang != null;
        if (hang is { } h)
        {
            _hangAt = h.At + new Vector2(0.5f, 0.5f);
            _chain.Bounds = new Rect2(Vector2.Zero, box.Size);
            _chain.Hang(h.Charm, h.Links, h.Kind, h.Tones, h.Top, Vector2.Zero);
            _chain.Visible = false;                                       // placed with the first pose
        }
        Position = box.Position;
        Size = box.Size;
        for (var i = 0; i < DrawnFrames; i++)
        {
            await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
            if (generation != _generation || !IsInsideTree()) return;
        }
        Ready = true;
        _content.Visible = _hasPose;
        ApplyRegion();
    }

    /// <summary>
    /// Shows the weapon as the swing rig holds it now: <paramref name="origin"/> and <paramref name="scale"/> take her frame's
    /// pixels to the desktop (scale.X below zero = she faces right). <paramref name="alpha"/> and <paramref name="size"/> are
    /// for the weapon coming out from behind her back.
    /// </summary>
    public void Set(Vector2 origin, Vector2 scale, SwingRig rig, float alpha = 1f, float size = 1f)
    {
        if (!Active) return;
        _frame.Position = _armFrame.Position = origin - (Vector2)Position;
        _frame.Scale = _armFrame.Scale = scale;
        var pose = rig.Current;
        _weapon.Position = pose.Grip;
        _weapon.Rotation = pose.Angle;
        _weapon.Scale = Vector2.One * size;
        _weapon.Modulate = new Color(1, 1, 1, alpha);
        Copy(_upper, rig.NearUpper, alpha);
        Copy(_fore, rig.NearFore, alpha);
        if (_hangs)
        {
            var anchor = _frame.Transform * (pose.Grip + (_hangAt - _grip).Rotated(pose.Angle) * size);
            if (!_hasPose) _chain.Hang2(anchor);
            _chain.Visible = true;
            _chain.Follow(anchor, size, alpha);
        }
        _hasPose = true;
        _content.Visible = Ready;
        ApplyRegion();
    }

    static void Copy(Sprite2D to, Sprite2D from, float alpha)
    {
        to.Texture = from.Texture;
        to.Offset = from.Offset;
        to.Position = from.Position;
        to.Rotation = from.Rotation;
        to.Modulate = new Color(1, 1, 1, alpha >= 0.99f ? 1f : 0f);       // her arm is already in her own window: doubled only to cover the grip
    }

    /// <summary>Lets through a box around the weapon, what hangs from it and her arm, as they are now and were a frame ago.</summary>
    void ApplyRegion()
    {
        if (!Ready || !_hasPose) return;
        var o = (Vector2)Position;
        var box = new Rect2(_frame.Transform * _weapon.Position, Vector2.Zero);
        foreach (var c in Corners()) box = box.Expand(c - o);
        box = box.Expand(_frame.Transform * _upper.Position);
        if (_hangs)
        {
            var reach = _chain.Reach + 8;
            box = box.Expand(_chain.Anchor - Vector2.One * reach).Expand(_chain.Anchor + Vector2.One * reach);
        }
        box = box.Grow(Pad);
        var both = _before.Size.X > 0 ? box.Merge(_before) : box;
        _before = box;
        both = both.Intersection(new Rect2(Vector2.Zero, Size));
        if (both.Size.X < 2 || both.Size.Y < 2) return;
        Showing = new Rect2(both.Position + o, both.Size);
        DisplayServer.WindowSetMousePassthrough(new[] { both.Position, new Vector2(both.End.X, both.Position.Y), both.End, new Vector2(both.Position.X, both.End.Y) }, GetWindowId());
    }

    /// <summary>The weapon is put away: held again, drawn empty, and small (it stays shown).</summary>
    public void End()
    {
        _generation++;
        Active = false;
        Ready = false;
        _hasPose = false;
        _before = default;
        _chain.Clear();
        _content.Visible = false;
        if (!Visible) return;
        Hold();
        Size = IdleSize;
    }
}
