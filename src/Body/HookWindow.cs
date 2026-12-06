using Godot;

namespace Lily.Body;

/// <summary>
/// The claw line outside her own window: the cord, the head on its end, and (while she hangs from it) the device in her raised
/// hand. One click-through window.
///
/// How it stays free of flashes and stale pictures (the window region rule, for a window that comes and goes):
///   1. It is shown ONCE, a few pixels big, and never hidden again. Showing a window flashes it white until its first picture
///      arrives, and nothing can clip that flash, because the region can only be set once the window exists.
///   2. While it is not in use, and whenever it is moved or resized, its region is a tiny triangle ("held"): whatever the window
///      holds then (an old shot, an undrawn buffer) cannot be seen.
///   3. After a move or resize it draws itself empty a few times before anything is let through.
///   4. What is let through is never the whole window, only a strip around the line as it is drawn now (with room for one
///      frame of movement), so even a wrong picture could only show in that strip.
/// </summary>
public partial class HookWindow : Window
{
    static readonly Color CordLight = new("e0a93b"), CordDark = new("6e4a14");
    static readonly Vector2[] HeldRegion = { new(0, 0), new(2, 0), new(0, 2) };
    static readonly Vector2I IdleSize = new(8, 8);
    const int DrawnFrames = 3;
    const float StripHalfWidth = 64f;       // the device and the open head are about 40 px across; the rest is room for a frame of swing
    const float StripLead = 90f;            // ahead of the head: it flies up to about 45 px per frame

    readonly Painter _painter;
    int _generation;
    bool _hasLine;

    public HookWindow(Texture2D body, Texture2D head, Texture2D headOpen, Vector2 grip, Vector2 muzzle, Vector2 tip, Vector2 headBack, int scale)
    {
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unfocusable = true;
        MousePassthrough = true;
        Size = IdleSize;
        _painter = new Painter
        {
            Body = body, Head = head, HeadOpen = headOpen, Grip = grip, Muzzle = muzzle, Tip = tip, HeadBack = headBack, Art = scale,
            TextureFilter = CanvasItem.TextureFilterEnum.Nearest,
        };
        AddChild(_painter);
    }

    /// <summary>Call once, after adding it to the tree: the window is shown (tiny, held) and stays shown for good.</summary>
    public void Open(Vector2I at)
    {
        Position = at;
        Size = IdleSize;
        Visible = true;
        Hold();
    }

    /// <summary>True from <see cref="Begin"/> to <see cref="End"/>: a line is out (or about to be).</summary>
    public bool Active { get; private set; }

    /// <summary>True once the window has drawn itself empty at its new place and lets the line through.</summary>
    public bool Ready { get; private set; }

    void Hold() => DisplayServer.WindowSetMousePassthrough(HeldRegion, GetWindowId());

    /// <summary>
    /// Puts the window over <paramref name="box"/> (desktop pixels): everything drawn until <see cref="End"/> must lie inside it. The line
    /// shows only a few drawn frames later, so call this when she starts to aim, not when the head flies.
    /// </summary>
    public async void Begin(Rect2I box)
    {
        var generation = ++_generation;
        Active = true;
        Ready = false;
        _hasLine = false;
        Hold();
        _painter.Blank = true;
        _painter.QueueRedraw();
        Position = box.Position;
        Size = box.Size;
        for (var i = 0; i < DrawnFrames; i++)
        {
            await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
            if (generation != _generation || !IsInsideTree()) return;
        }
        Ready = true;
        ApplyRegion();
    }

    /// <summary>
    /// Draws the line (desktop pixels): the head with its tip at <paramref name="headTip"/> pointing along <paramref name="dir"/>, and the
    /// cord back to <paramref name="cordFrom"/>. With <paramref name="deviceGrip"/> the device itself is drawn too, gripped there and
    /// pointing along <paramref name="dir"/>, and the cord starts at its muzzle instead.
    /// </summary>
    public void Set(Vector2 cordFrom, Vector2 headTip, Vector2 dir, bool open, Vector2? deviceGrip = null)
    {
        if (!Active) return;
        var origin = (Vector2)Position;
        _painter.CordFrom = cordFrom - origin;
        _painter.HeadTip = headTip - origin;
        _painter.Dir = dir.LengthSquared() > 0.0001f ? dir.Normalized() : Vector2.Up;
        _painter.Open = open;
        _painter.DeviceGrip = deviceGrip - origin;
        _painter.Blank = false;
        _painter.QueueRedraw();
        _hasLine = true;
        ApplyRegion();
    }

    /// <summary>Lets through only a strip around the line as it is now: from behind the device (or the cord's start) to a little ahead of the head.</summary>
    void ApplyRegion()
    {
        if (!Ready || !_hasLine) return;
        var back = _painter.DeviceGrip ?? _painter.CordFrom;
        var along = _painter.HeadTip - back;
        var d = along.LengthSquared() > 1f ? along.Normalized() : _painter.Dir;
        var n = new Vector2(-d.Y, d.X) * StripHalfWidth;
        var a = back - d * 40f;
        var b = _painter.HeadTip + d * StripLead;
        DisplayServer.WindowSetMousePassthrough(new[] { a + n, b + n, b - n, a - n }, GetWindowId());
    }

    /// <summary>The line is put away: held again, drawn empty, and small (it stays shown).</summary>
    public void End()
    {
        _generation++;
        Active = false;
        Ready = false;
        _hasLine = false;
        if (!Visible) return;
        Hold();
        _painter.Blank = true;
        _painter.QueueRedraw();
        Size = IdleSize;
    }

    sealed partial class Painter : Node2D
    {
        public Texture2D Body = null!, Head = null!, HeadOpen = null!;
        public Vector2 Grip, Muzzle, Tip, HeadBack;      // in the pictures' own pixels (they point left)
        public int Art = 2;
        public Vector2 CordFrom, HeadTip, Dir = Vector2.Up;
        public Vector2? DeviceGrip;
        public bool Open;
        public bool Blank = true;

        public override void _Draw()
        {
            if (Blank) return;
            // the pictures point left: turned so that left is along the line, and kept the right way up when it points to the right
            var turn = Dir.Angle() + Mathf.Pi;
            var scale = new Vector2(Art, Dir.X > 0 ? -Art : Art);
            var from = DeviceGrip is { } g ? g + Dir * (Grip.X - Muzzle.X) * Art : CordFrom;
            var to = HeadTip - Dir * (HeadBack.X - Tip.X) * Art;
            if ((to - from).Dot(Dir) > 0)
            {
                DrawLine(from, to, CordDark, Art + 2);
                DrawLine(from, to, CordLight, Art);
            }
            if (DeviceGrip is { } grip)
            {
                DrawSetTransform(grip, turn, scale);
                DrawTexture(Body, -Grip);
            }
            DrawSetTransform(HeadTip, turn, scale);
            DrawTexture(Open ? HeadOpen : Head, -Tip);
            DrawSetTransform(Vector2.Zero, 0, Vector2.One);
        }
    }
}
