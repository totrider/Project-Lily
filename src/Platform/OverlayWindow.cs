using System;
using System.Threading.Tasks;
using Godot;

namespace Lily.Platform;

/// <summary>
/// The shared rules for every click-through effect window that lives beside her own window (claw line, cord, weapon, thrown
/// things, arrows). A window like that can only be kept free of white boxes, black boxes and stale pictures by following
/// these rules together; before this base each window copied them by hand.
///
///   1. It is shown ONCE, tiny, and never hidden again (<see cref="Open"/>): showing a window flashes it until its first
///      picture arrives, and nothing can clip that flash, because a window region can only be set once the window exists.
///   2. While it is not in use, and whenever it is moved or resized, its region is a tiny triangle (<see cref="Hold"/>):
///      whatever the window holds then (an old shot, an undrawn buffer) cannot be seen.
///   3. After a move or resize it draws itself empty, and nothing is let through until <see cref="Settle"/> says the picture
///      has had time to reach the screen. That is a number of drawn frames AND a minimum time: on a slow machine frames come
///      late and are presented late, so frames alone are not a measure of time.
///   4. A window never hangs over the edge of the desktop (<see cref="Fit"/>): the part of a window outside every monitor is
///      not composed, so when it moves back into view it shows an unpainted strip. Whatever draws in a clipped box draws in
///      desktop pixels relative to the window's <see cref="Window.Position"/>, so a smaller box only cuts what could not be seen.
/// </summary>
public abstract partial class OverlayWindow : Window
{
    protected static readonly Vector2[] HeldRegion = { new(0, 0), new(2, 0), new(0, 2) };
    protected static readonly Vector2I IdleSize = new(8, 8);

    /// <summary>At least this many drawn frames, and at least this long, before a moved window lets anything through.</summary>
    public const int SettleFrames = 3;
    public const ulong SettleMilliseconds = 150;

    /// <summary>The area windows must stay inside (every monitor, desktop pixels). Null = no limit (tests, fake desktops).</summary>
    public static Func<Rect2I?>? DesktopBounds { get; set; }

    /// <summary>All monitors' full rectangles together (the taskbar strip is part of a monitor).</summary>
    public static Rect2I? MonitorsBounds()
    {
        var count = DisplayServer.GetScreenCount();
        if (count == 0) return null;
        var all = new Rect2I(DisplayServer.ScreenGetPosition(0), DisplayServer.ScreenGetSize(0));
        for (var i = 1; i < count; i++) all = all.Merge(new Rect2I(DisplayServer.ScreenGetPosition(i), DisplayServer.ScreenGetSize(i)));
        return all;
    }

    /// <summary>Makes a native window one that clicks go through, other programs' windows under it included (null = no real desktop).</summary>
    public static Action<long>? LetClicksThrough { get; set; }

    /// <summary>
    /// No click ever lands on this window. (MousePassthrough alone only passes them on to windows of this program.) Every time it is
    /// shown the system makes a new window of it, so it is told anew each time.
    /// </summary>
    public static void NeverCatchClicks(Window window) => window.VisibilityChanged += () => PassClicks(window);

    static void PassClicks(Window window)
    {
        if (window.Visible && LetClicksThrough != null) LetClicksThrough(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, window.GetWindowId()));
    }

    /// <summary>The user can click it, at least at times. All others let every click through to whatever is under them.</summary>
    protected virtual bool CatchesClicks => false;

    int _generation;

    protected OverlayWindow()
    {
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unfocusable = true;
        MousePassthrough = true;
        Size = IdleSize;
        VisibilityChanged += () => { if (!CatchesClicks) PassClicks(this); };
    }

    /// <summary>Call once, after adding it to the tree: the window is shown (tiny, held) and stays shown for good.</summary>
    public void Open(Vector2I at)
    {
        Position = at;
        Size = IdleSize;
        Visible = true;
        Hold();
    }

    protected virtual void Hold() => DisplayServer.WindowSetMousePassthrough(HeldRegion, GetWindowId());

    /// <summary><paramref name="box"/> cut to the desktop: no overlay window ever sticks out over the edge of every monitor.</summary>
    public static Rect2I Fit(Rect2I box)
    {
        if (DesktopBounds?.Invoke() is not { } desk) return box;
        var cut = box.Intersection(desk);
        return cut.Size.X > 0 && cut.Size.Y > 0 ? cut : box;
    }

    /// <summary>
    /// Where a window of <paramref name="box"/>'s size, wanted at <paramref name="box"/>, can really be: slid (not shrunk) back onto the
    /// desktop. For a window that cannot be cut smaller, like one that is drawn around a fixed middle.
    /// </summary>
    public static Vector2I Keep(Rect2I box)
    {
        if (DesktopBounds?.Invoke() is not { } desk) return box.Position;
        return new Vector2I(
            Math.Clamp(box.Position.X, desk.Position.X, Math.Max(desk.Position.X, desk.End.X - box.Size.X)),
            Math.Clamp(box.Position.Y, desk.Position.Y, Math.Max(desk.Position.Y, desk.End.Y - box.Size.Y)));
    }

    /// <summary>Starts a new use of the window: whatever an earlier <see cref="Settle"/> was waiting for is abandoned.</summary>
    protected int Restart() => ++_generation;

    /// <summary>The use of the window has ended: a pending <see cref="Settle"/> gives up.</summary>
    protected void Cancel() => _generation++;

    /// <summary>
    /// Waits until the window, moved or resized just now, has drawn itself empty and the picture has had time to be shown: false
    /// if the window was restarted, ended or left the tree meanwhile (then do nothing more).
    /// </summary>
    protected async Task<bool> Settle(int generation)
    {
        var since = Time.GetTicksMsec();
        for (var i = 0; i < SettleFrames; i++)
        {
            await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
            if (generation != _generation || !IsInsideTree()) return false;
        }
        var left = (long)SettleMilliseconds - (long)(Time.GetTicksMsec() - since);
        if (left > 0)
        {
            // a timer, not more frames: the engine draws nothing while nothing changes, so more frames might never come
            await ToSignal(GetTree().CreateTimer(left / 1000.0), SceneTreeTimer.SignalName.Timeout);
            if (generation != _generation || !IsInsideTree()) return false;
        }
        return true;
    }
}
