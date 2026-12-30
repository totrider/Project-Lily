using Godot;
using Lily.Platform;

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
public partial class HookWindow : OverlayWindow
{
    const float StripHalfWidth = 64f;       // the device and the open head are about 40 px across; the rest is room for a frame of swing
    const float StripLead = 90f;            // ahead of the head: it flies up to about 45 px per frame

    readonly Painter _painter;
    bool _hasLine;

    public HookWindow(float scale)
    {
        _painter = new Painter { Art = scale, TextureFilter = CanvasItem.TextureFilterEnum.Nearest, TextureRepeat = CanvasItem.TextureRepeatEnum.Enabled };
        AddChild(_painter);
    }

    /// <summary>The claw line it draws. (Given before every shot: she may have another one by then.)</summary>
    public GearArt.ClawLine Claw { get => _painter.Claw; set => _painter.Claw = value; }
    /// <summary>What its moving parts are doing now.</summary>
    public GearArt.ClawMoment Moment => _painter.Moment;
    /// <summary>Which frame of a moving cord shows (it moves only while a line is out).</summary>
    public int CordFrame => _painter.CordFrame;

    /// <summary>The pictures are drawn upside down along the line, because the line was shot to the right (they are drawn pointing left).</summary>
    public bool Mirrored => _painter.Mirrored;
    /// <summary>Which way the line points now.</summary>
    public Vector2 Dir => _painter.Dir;

    /// <summary>True from <see cref="Begin"/> to <see cref="End"/>: a line is out (or about to be).</summary>
    public bool Active { get; private set; }

    /// <summary>True once the window has drawn itself empty at its new place and lets the line through.</summary>
    public bool Ready { get; private set; }

    /// <summary>
    /// Puts the window over <paramref name="box"/> (desktop pixels, cut to the desktop): everything drawn until <see cref="End"/> must lie
    /// inside it. The line shows only a moment later, so call this when she starts to aim, not when the head flies.
    /// </summary>
    /// <param name="right">Whether she shoots to the right. Hook and device stay that way up until <see cref="End"/>, also when a swing
    /// carries her past the lowest point: a hook that has bitten does not turn over.</param>
    public async void Begin(Rect2I box, bool right)
    {
        _painter.Mirrored = right;
        var generation = Restart();
        Active = true;
        Ready = false;
        _hasLine = false;
        Hold();
        _painter.Blank = true;
        _painter.QueueRedraw();
        box = Fit(box);
        Position = box.Position;
        Size = box.Size;
        if (!await Settle(generation)) return;
        Ready = true;
        ApplyRegion();
    }

    /// <summary>
    /// Draws the line (desktop pixels): the head with its tip at <paramref name="headTip"/> pointing along <paramref name="dir"/>, and the
    /// cord back to <paramref name="cordFrom"/>. With <paramref name="deviceGrip"/> the device itself is drawn too, gripped there and
    /// pointing along <paramref name="dir"/>, and the cord starts at its muzzle instead.
    /// </summary>
    public void Set(Vector2 cordFrom, Vector2 headTip, Vector2 dir, GearArt.ClawMoment moment, Vector2? deviceGrip = null)
    {
        if (!Active) return;
        var origin = (Vector2)Position;
        _painter.CordFrom = cordFrom - origin;
        _painter.HeadTip = headTip - origin;
        _painter.Dir = dir.LengthSquared() > 0.0001f ? dir.Normalized() : Vector2.Up;
        _painter.Moment = moment;
        _painter.DeviceGrip = deviceGrip - origin;
        _painter.CordFrame = Effects.Light ? 0 : (int)(Time.GetTicksMsec() / (GearArt.FrameSeconds * 1000f)) % _painter.Claw.Cord.Frames;      // (she calls this every frame)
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
        Cancel();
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
        public GearArt.ClawLine Claw = null!;
        public int CordFrame;
        public float Art = 2;
        public Vector2 CordFrom, HeadTip, Dir = Vector2.Up;
        public Vector2? DeviceGrip;
        public GearArt.ClawMoment Moment = new();
        public bool Mirrored;
        public bool Blank = true;

        public override void _Draw()
        {
            if (Blank) return;
            // the pictures point left: turned so that left is along the line, and mirrored so that a line shot to the right starts the right way up
            var turn = Dir.Angle() + Mathf.Pi;
            var scale = new Vector2(Art, Mirrored ? -Art : Art);
            var from = (DeviceGrip is { } g ? g + Dir * Claw.ToMuzzle * Art : CordFrom) - Dir * Art;      // both ends a pixel inside what they are fastened to
            var to = HeadTip - Dir * (Claw.Hook.Length - 1f) * Art;
            var length = (to - from).Dot(Dir) / Art;
            if (length > 0f)
            {
                // the pattern starts at the hook, so the cord comes out of the barrel instead of growing at the other end
                var cord = Claw.Cord;
                DrawSetTransform(to, (from - to).Angle(), scale);
                float half = cord.Rows / 2f, x = length / cord.Period, y0 = CordFrame / (float)cord.Frames, y1 = y0 + 1f / cord.Frames;
                DrawPolygon(new[] { new Vector2(0, -half), new Vector2(length, -half), new Vector2(length, half), new Vector2(0, half) }, new[] { Colors.White },
                    new[] { new Vector2(0, y0), new Vector2(x, y0), new Vector2(x, y1), new Vector2(0, y1) }, cord.Sheet);
            }
            if (DeviceGrip is { } grip)
            {
                DrawSetTransform(grip, turn, scale);
                Claw.Draw(this, false, Moment);
            }
            DrawSetTransform(HeadTip, turn, scale);
            var hook = Claw.Hook;
            DrawTextureRectRegion(hook.Sheet, new Rect2(-hook.At, hook.Size), hook.Region(Moment));
            DrawSetTransform(Vector2.Zero, 0, Vector2.One);
        }
    }
}
