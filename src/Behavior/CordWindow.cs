using Godot;

namespace Lily.Behavior;

/// <summary>
/// The cord between her bow hand and an arrow that is tied to it: a line in a click-through window of its own.
/// It follows the window region rule the same way the claw line's window does: shown once, tiny, and never hidden; held
/// (a tiny triangle let through) while unused and whenever it is moved or resized; drawn empty a few frames after that; and
/// what is let through is only a strip around the cord as it is drawn now.
/// </summary>
public partial class CordWindow : Window
{
    static readonly Color CordLight = new("e0a93b"), CordDark = new("6e4a14");
    static readonly Vector2[] HeldRegion = { new(0, 0), new(2, 0), new(0, 2) };
    static readonly Vector2I IdleSize = new(8, 8);
    const int DrawnFrames = 3;
    const float StripHalfWidth = 28f;       // room for a frame of sideways movement at either end
    const float StripLead = 70f;            // past each end: the arrow flies up to about 45 px per frame

    readonly Painter _painter = new();
    int _generation;
    bool _hasLine;

    public CordWindow()
    {
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unfocusable = true;
        MousePassthrough = true;
        Size = IdleSize;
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

    /// <summary>True from <see cref="Begin"/> to <see cref="End"/>.</summary>
    public bool Active { get; private set; }
    /// <summary>True once the window has drawn itself empty at its new place and lets the cord through.</summary>
    public bool Ready { get; private set; }
    /// <summary>The area the cord may be drawn in (desktop pixels), from <see cref="Begin"/>.</summary>
    public Rect2I Box { get; private set; }
    /// <summary>The cord as last drawn (desktop pixels).</summary>
    public Vector2 From { get; private set; }
    public Vector2 To { get; private set; }

    void Hold() => DisplayServer.WindowSetMousePassthrough(HeldRegion, GetWindowId());

    /// <summary>Puts the window over <paramref name="box"/>. The cord shows only a few drawn frames later, so call this when she
    /// starts to aim, not when the arrow flies.</summary>
    public async void Begin(Rect2I box)
    {
        var generation = ++_generation;
        Active = true;
        Ready = false;
        _hasLine = false;
        Box = box;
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

    /// <summary>Draws the cord between two points (desktop pixels). <paramref name="slack"/> 0..1 lets it hang a little.</summary>
    public void Set(Vector2 from, Vector2 to, float slack = 0f)
    {
        if (!Active) return;
        From = from; To = to;
        var origin = (Vector2)Position;
        _painter.A = from - origin;
        _painter.B = to - origin;
        _painter.Sag = Mathf.Clamp(slack, 0f, 1f) * Mathf.Min(40f, from.DistanceTo(to) * 0.12f);
        _painter.Blank = false;
        _painter.QueueRedraw();
        _hasLine = true;
        ApplyRegion();
    }

    void ApplyRegion()
    {
        if (!Ready || !_hasLine) return;
        var along = _painter.B - _painter.A;
        var d = along.LengthSquared() > 1f ? along.Normalized() : Vector2.Right;
        var n = new Vector2(-d.Y, d.X) * (StripHalfWidth + _painter.Sag);
        var a = _painter.A - d * StripLead;
        var b = _painter.B + d * StripLead;
        DisplayServer.WindowSetMousePassthrough(new[] { a + n, b + n, b - n, a - n }, GetWindowId());
    }

    /// <summary>The cord is put away: held again, drawn empty, and small (it stays shown).</summary>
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
        public Vector2 A, B;
        public float Sag;
        public bool Blank = true;

        public override void _Draw()
        {
            if (Blank) return;
            var pts = new Vector2[9];                                    // a shallow hanging curve; straight when taut
            for (var i = 0; i < pts.Length; i++)
            {
                var t = i / (pts.Length - 1f);
                pts[i] = A.Lerp(B, t) + new Vector2(0, Sag * 4f * t * (1f - t));
            }
            DrawPolyline(pts, CordDark, 4f);
            DrawPolyline(pts, CordLight, 2f);
        }
    }
}
