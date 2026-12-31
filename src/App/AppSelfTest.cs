using System;
using System.Diagnostics;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Body;
using Lily.Platform;
using static Lily.Platform.NativeWindows;

namespace Lily.App;

/// <summary>
/// Desktop test (run with: godot --path . -- --desktoptest=PARTS, PARTS being any of clickthrough,confetti,carry,perch).
/// DISRUPTIVE: "carry" drives the real mouse and "perch" opens a real Notepad window. It is not a routine test: run only
/// the part that a change to the real-desktop code needs, once, when that change is made. Without PARTS every part runs.
/// It works on the second monitor when there is one.
/// The everyday test is <see cref="AppQuietTest"/>. Prints PASS/FAIL lines, and quits with a non-zero exit code if
/// anything failed.
/// </summary>
public partial class AppSelfTest : Node
{
    int _failures;
    Vector2I _o;   // top-left of the monitor the test runs on; all positions below are relative to it
    Window _win = null!;
    IDesktopSensor _sensor = null!;
    BodyController _body = null!;

    public async void Run(Window win, IDesktopSensor sensor, BodyController body, string[] parts)
    {
        _win = win; _sensor = sensor; _body = body;
        // work on a monitor that is not the main one, when there is one
        for (var s = 0; s < DisplayServer.GetScreenCount(); s++)
            if (s != DisplayServer.GetPrimaryScreen()) { _o = DisplayServer.ScreenGetUsableRect(s).Position; _win.CurrentScreen = s; break; }
        try
        {
            await Delay(0.5);
            bool Wanted(string part) => parts.Length == 0 || Array.IndexOf(parts, part) >= 0;
            foreach (var p in parts)
                if (p is not ("clickthrough" or "confetti" or "carry" or "perch")) Check(false, $"unknown part '{p}' (use clickthrough, confetti, carry, perch)");
            if (Wanted("clickthrough")) await TestClickThrough();
            if (Wanted("confetti")) await TestConfetti();
            if (Wanted("carry")) await TestCarry();
            if (Wanted("perch")) await TestPerchMoveMinimizeClose();
        }
        catch (Exception e)
        {
            Check(false, $"self-test crashed: {e}");
        }
        GD.Print(_failures == 0 ? "SELFTEST RESULT: ALL PASSED" : $"SELFTEST RESULT: {_failures} FAILED");
        GetTree().Quit(_failures == 0 ? 0 : 1);
    }

    void Check(bool ok, string what)
    {
        if (!ok) _failures++;
        GD.Print($"{(ok ? "PASS" : "FAIL")}: {what}");
    }

    async Task Delay(double seconds) => await ToSignal(GetTree().CreateTimer(seconds), SceneTreeTimer.SignalName.Timeout);

    async Task WaitUntil(Func<bool> condition, double timeout)
    {
        var until = Time.GetTicksMsec() + timeout * 1000;
        while (!condition() && Time.GetTicksMsec() < until) await Delay(0.05);
    }

    /// <summary>A point in window coordinates that is inside her silhouette (hitbox centroid).</summary>
    static Vector2I CarryPoint()
    {
        var sum = Vector2.Zero;
        foreach (var v in BodySprite.Hitbox) sum += v;
        var c = sum / BodySprite.Hitbox.Length;
        return new Vector2I((int)c.X, (int)c.Y);
    }

    // 1: only the sprite is clickable
    async Task TestClickThrough()
    {
        _win.Position = _o + new Vector2I(1000, 600);
        await Delay(0.3);
        var hwnd = new IntPtr(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle));
        var p = _win.Position;
        // Godot clips the window to the hitbox with a window region, so the system's own hit test answers.
        var c = CarryPoint();
        var inside = WindowFromPoint(new POINT { X = p.X + c.X, Y = p.Y + c.Y });
        var outside = WindowFromPoint(new POINT { X = p.X + 2, Y = p.Y + 2 });
        Check(inside == hwnd, $"click on the sprite reaches Lily (window under cursor {inside}, hers {hwnd})");
        Check(outside != hwnd, "click beside the sprite passes through to what is underneath");
    }

    // 1b: a party popper's confetti covers a good part of the screen, but never catches a click
    async Task TestConfetti()
    {
        var screen = DisplayServer.ScreenGetUsableRect(_win.CurrentScreen);
        var middle = (Vector2)screen.Position + (Vector2)screen.Size / 2;
        foreach (var through in new[] { false, true })          // first without the switch: that the check can tell the two apart
        {
            var popper = new PopperWindow();
            AddChild(popper);
            OverlayWindow.LetClicksThrough = through ? _sensor.LetClicksThrough : null;
            popper.Open(screen.Position);
            var hwnd = new IntPtr(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, popper.GetWindowId()));
            popper.Load(middle + new Vector2(-400, 200), middle, screen);
            await Delay(0.6);
            popper.Fire(middle + new Vector2(-400, 200));
            await Delay(0.5);
            var at = new POINT { X = (int)middle.X, Y = (int)middle.Y };
            // asked from another thread, as another program would: this one's own windows get to answer for themselves
            var hit = await Task.Run(() => WindowFromPoint(at));
            Check(through ? hit != hwnd : hit == hwnd, through ? "a click on the confetti goes to what is under it" : "(without the switch the confetti's window catches it)");
            Check(IsWindowVisible(hwnd) && popper.Confetti.Any(), "the confetti is in the air");
            popper.PutAway();
            popper.QueueFree();
            await Delay(0.2);
        }

        // the switch is on for windows that are never clicked, each time they are shown, and off for those that are
        static bool Passes(Window w) => (GetWindowLongPtr(new IntPtr(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, w.GetWindowId())), GWL_EXSTYLE).ToInt64()
            & (WS_EX_LAYERED | WS_EX_TRANSPARENT)) == (WS_EX_LAYERED | WS_EX_TRANSPARENT);
        foreach (var (w, never) in new (OverlayWindow, bool)[] { (new SeedWindow(), true), (new TrapWindow(), true), (new TargetWindow(), true), (new LanternWindow(), true),
            (new SunWindow(), false), (new CritterWindow(), false), (new FishingWindow(), false), (new HuntWindow(), false) })
        {
            AddChild(w);
            w.Open(screen.Position);
            await Delay(0.05);
            Check(Passes(w) == never, $"{w.GetType().Name}: {(never ? "lets every click through" : "can be clicked")}");
            w.QueueFree();
        }
        var bubble = new Lily.Behavior.SpeechBubble(_win, Vector2I.Zero, () => screen);
        AddChild(bubble);
        for (var i = 1; i <= 2; i++)
        {
            bubble.Visible = true;
            await Delay(0.05);
            Check(Passes(bubble), $"the speech bubble lets every click through (shown {i}x)");
            bubble.Visible = false;
            await Delay(0.05);
        }
        bubble.QueueFree();
    }

    // 2: the real mouse can pick her up and drop her
    async Task TestCarry()
    {
        _win.Position = _o + new Vector2I(1000, 600);
        await Delay(0.3);
        var start = _win.Position;
        var grab = CarryPoint();
        SetCursorPos(start.X + grab.X, start.Y + grab.Y);
        await Delay(0.15);
        mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, UIntPtr.Zero);
        await Delay(0.5);   // she leaps up and grabs the cursor
        var cursor = DisplayServer.MouseGetPosition();
        var held = _win.Position;
        var grip = cursor - held;
        Check(((Vector2)grip).DistanceTo(_body.GripInWindow) <= 2, $"the cursor is at her gripping hand: {grip}, expected {_body.GripInWindow}");
        for (var i = 1; i <= 10; i++)
        {
            SetCursorPos(cursor.X - i * 30, cursor.Y - i * 20);
            await Delay(0.03);
        }
        await Delay(0.2);
        var moved = _win.Position - held;
        Check(_body.State == BodyController.BodyState.Carried, $"state is Carried while the button is held (is {_body.State})");
        Check(Math.Abs(moved.X + 300) <= 4 && Math.Abs(moved.Y + 200) <= 4, $"window followed the mouse by {moved} (expected (-300, -200))");
        mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, UIntPtr.Zero);
        // Dropped above a real window she perches on it; otherwise she falls to the ground. Either is correct.
        await WaitUntil(() => _body.State is BodyController.BodyState.Ground or BodyController.BodyState.Perched, 4);
        Check(_body.State is BodyController.BodyState.Ground or BodyController.BodyState.Perched,
            $"after the drop she fell or perched (is {_body.State})");
    }

    // 3: stand on a window, follow it, fall when minimized, fall when closed
    async Task TestPerchMoveMinimizeClose()
    {
        using var notepad = Process.Start("notepad.exe")!;
        await WaitUntil(() => { notepad.Refresh(); return notepad.MainWindowHandle != IntPtr.Zero; }, 8);
        var hwnd = notepad.MainWindowHandle;
        Check(hwnd != IntPtr.Zero, "Notepad test window opened");
        if (hwnd == IntPtr.Zero) return;
        var id = new WindowId(hwnd.ToInt64());

        SetWindowPos(hwnd, IntPtr.Zero, _o.X + 600, _o.Y + 400, 500, 400, SWP_NOZORDER | SWP_NOACTIVATE);
        await Delay(0.5);
        _sensor.TryGetBounds(id, out var b1);

        Check(_body.PerchOn(id), "Notepad accepted as a standable window");
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 3);
        Check(_body.State == BodyController.BodyState.Perched, $"hopped up and is Perched (is {_body.State})");
        Check(_win.Position.Y == b1.Y - BodySprite.FeetY, $"feet on the top edge: window y {_win.Position.Y}, expected {b1.Y - BodySprite.FeetY}");

        SetWindowPos(hwnd, IntPtr.Zero, _o.X + 900, _o.Y + 300, 500, 400, SWP_NOZORDER | SWP_NOACTIVATE);
        await Delay(0.6);
        _sensor.TryGetBounds(id, out var b2);
        Check(_win.Position.Y == b2.Y - BodySprite.FeetY && _win.Position.X >= b2.X && _win.Position.X <= b2.Right,
            $"followed the window when it moved: window {_win.Position}, notepad top-left ({b2.X},{b2.Y})");

        ShowWindow(hwnd, SW_MINIMIZE);
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_body.State == BodyController.BodyState.Ground && _win.Position.Y > b2.Y, "minimized the window: she fell to the ground");

        ShowWindow(hwnd, 9 /* SW_RESTORE */);
        await Delay(0.5);
        SetWindowPos(hwnd, IntPtr.Zero, _o.X + 600, _o.Y + 400, 500, 400, SWP_NOZORDER | SWP_NOACTIVATE);
        await Delay(0.3);
        _body.PerchOn(id);
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched, 3);
        Check(_body.State == BodyController.BodyState.Perched, "perched again after restoring");

        notepad.Kill();
        await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 4);
        Check(_body.State == BodyController.BodyState.Ground, "closed the window: she fell to the ground");
    }
}
