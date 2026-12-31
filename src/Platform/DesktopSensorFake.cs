using System;
using System.Collections.Generic;

namespace Lily.Platform;

/// <summary>
/// A pretend desktop for tests: windows exist only in memory, so nothing appears on screen, nothing takes focus and the
/// real mouse is never touched. The test opens, moves, closes and focuses windows; the same events are raised as on a
/// real desktop.
/// </summary>
public sealed class DesktopSensorFake : IDesktopSensor
{
    readonly Dictionary<long, DesktopRect> _windows = new();
    long _nextId = 1;
    WindowId _foreground;

    public event Action<WindowId>? WindowMoved;
    public event Action<WindowId>? WindowGone;
    public event Action<WindowId>? ForegroundChanged;
    public event Action? PointerMoved;
    /// <summary>A test moves the pointer (the test sets where it is through the body's own pointer source).</summary>
    public void MovePointer() => PointerMoved?.Invoke();

    public event Action? KeyActivity;
    /// <summary>What the last <see cref="SetKeyWatch"/> asked for.</summary>
    public bool KeyWatch { get; private set; }
    public void SetKeyWatch(bool on) => KeyWatch = on;
    /// <summary>A test types a key; like the real hook, nothing is raised unless the watch is on.</summary>
    public void PressKey() { if (KeyWatch) KeyActivity?.Invoke(); }

    public event Action? EscapePressed;
    public bool EscapeWatch { get; private set; }
    public void SetEscapeWatch(bool on) => EscapeWatch = on;
    /// <summary>A test presses Escape; like the real hook, nothing is raised unless it is waited for.</summary>
    public void PressEscape() { if (EscapeWatch) EscapePressed?.Invoke(); }

    /// <summary>Where the last <see cref="MoveCursor"/> put the pretend pointer.</summary>
    public (int X, int Y) Cursor { get; private set; }
    public void MoveCursor(int x, int y) => Cursor = (x, y);
    public event Action? CursorGrabEnded;
    public bool CursorGrab { get; private set; }
    public void SetCursorGrab(bool on) => CursorGrab = on;
    public event Action<WindowId, int, int>? WindowClicked;
    public bool ClickWatch { get; private set; }
    public void SetClickWatch(bool on) => ClickWatch = on;
    /// <summary>A test clicks in a window; like the real hook, nothing is raised unless clicks are watched.</summary>
    public void Click(WindowId id, int x, int y) { if (ClickWatch) WindowClicked?.Invoke(id, x, y); }
    /// <summary>A test clicks (or presses Escape); like the real hook, nothing is raised unless she is holding the pointer.</summary>
    public void UserTakesCursorBack() { if (CursorGrab) CursorGrabEnded?.Invoke(); }

    public void Start() { }

    public event Action? RecorderChanged;
    public string Recorder { get; private set; } = "";
    /// <summary>What the last <see cref="SetRecorderWatch"/> asked for (null: the watch is off).</summary>
    public IReadOnlyCollection<string>? RecorderWatch { get; private set; }
    readonly List<string> _running = new();

    public void SetRecorderWatch(IReadOnlyCollection<string>? programs)
    {
        RecorderWatch = programs is { Count: > 0 } ? programs : null;
        SeeRecorders();
    }

    /// <summary>A test starts or closes a program; like the real watch, only programs on the watched list are noticed.</summary>
    public void StartProgram(string name) { _running.Add(name); SeeRecorders(); }
    public void StopProgram(string name) { _running.Remove(name); SeeRecorders(); }

    void SeeRecorders()
    {
        var now = "";
        if (RecorderWatch != null)
            foreach (var p in _running)
                foreach (var w in RecorderWatch)
                    if (now.Length == 0 && string.Equals(p, w, StringComparison.OrdinalIgnoreCase)) now = p;
        if (now == Recorder) return;
        Recorder = now;
        RecorderChanged?.Invoke();
    }
    public void ConfigureOverlayWindow(long nativeHandle) { }
    public void LetClicksThrough(long nativeHandle) { }
    public void RaiseOverlay(long nativeHandle) { }
    public void SetWindowIcon(long nativeHandle, byte[] png) { }

    /// <summary>The window Lily's own window was last placed behind, or None while it is in the always-on-top layer.</summary>
    public WindowId BehindWindow { get; private set; }
    public void PlaceBehind(long nativeHandle, WindowId behind) => BehindWindow = behind;
    public void RestoreTopmost(long nativeHandle) => BehindWindow = WindowId.None;

    /// <summary>What the last <see cref="SetOverlayVisible"/> asked for.</summary>
    public bool OverlayVisible { get; private set; } = true;
    public void SetOverlayVisible(long nativeHandle, bool visible) => OverlayVisible = visible;
    public void Dispose() { }

    public WindowId GetForeground() => _foreground;

    readonly Dictionary<long, WindowInfo> _info = new();
    public void SetInfo(WindowId id, string title, string program, string path = "") => _info[id.Value] = new WindowInfo(title, program, path);
    public WindowInfo GetInfo(WindowId id) => _info.TryGetValue(id.Value, out var i) ? i : new WindowInfo("", "");

    /// <summary>Windows a test marks as the desktop shell.</summary>
    public HashSet<long> Shell { get; } = new();
    public bool IsShellWindow(WindowId id) => Shell.Contains(id.Value);

    public WindowId TaskbarAt(int x, int y)
    {
        foreach (var id in Shell)
            if (_windows.TryGetValue(id, out var r) && x >= r.X && x < r.Right && y >= r.Y && y < r.Bottom) return new WindowId(id);
        return default;
    }

    /// <summary>Windows a test marks as a system pop-up or a helper window: in front, but no program of the user's.</summary>
    public HashSet<long> NotPrograms { get; } = new();
    public bool IsProgramWindow(WindowId id) => !id.IsNone && !Shell.Contains(id.Value) && !NotPrograms.Contains(id.Value);

    public bool TryGetBounds(WindowId id, out DesktopRect bounds) => _windows.TryGetValue(id.Value, out bounds);

    public bool IsStandable(WindowId id, int minTopY) => _windows.TryGetValue(id.Value, out var r) && r.Y >= minTopY;

    public bool IsTopEdgeVisible(WindowId id, int x)
    {
        // the pretend desktop's front window is the foreground one
        if (_foreground == id || _foreground.IsNone || !_windows.TryGetValue(id.Value, out var edge) || !_windows.TryGetValue(_foreground.Value, out var front)) return true;
        return !(x >= front.X && x < front.Right && edge.Y + 2 >= front.Y && edge.Y + 2 < front.Bottom);
    }

    public bool IsClearInFront(WindowId id, int x, int y)
    {
        if (_foreground == id || _foreground.IsNone || !_windows.TryGetValue(_foreground.Value, out var front)) return true;
        return !(x >= front.X && x < front.Right && y >= front.Y && y < front.Bottom);
    }

    /// <summary>Windows a test marks as full-screen programs (a game). Size alone does not make one: a maximized window is just big.</summary>
    public HashSet<long> Fullscreen { get; } = new();
    public bool IsFullscreen(WindowId id) => Fullscreen.Contains(id.Value) && !Shell.Contains(id.Value);

    public bool IsCoveredByFullscreen(int x, int y)
    {
        bool Holds(DesktopRect r) => x >= r.X && x < r.Right && y >= r.Y && y < r.Bottom;
        // the pretend desktop's front window is the foreground one; behind it, any full-screen window there covers the point
        if (!_foreground.IsNone && _windows.TryGetValue(_foreground.Value, out var front) && Holds(front)) return IsFullscreen(_foreground);
        foreach (var (id, r) in _windows) if (Holds(r) && IsFullscreen(new WindowId(id))) return true;
        return false;
    }

    public string GetWallpaperPath() => "";

    public IReadOnlyList<WindowId> StandableWindows(int minTopY)
    {
        var found = new List<WindowId>();
        foreach (var (id, r) in _windows) if (r.Y >= minTopY) found.Add(new WindowId(id));
        return found;
    }

    public WindowId FindPerchBelow(int feetX, int feetY, int minTopY)
    {
        var best = WindowId.None;
        var bestY = int.MaxValue;
        foreach (var (id, r) in _windows)
        {
            if (r.Y < minTopY || r.Y < feetY || feetX < r.X || feetX > r.Right || r.Y >= bestY) continue;
            best = new WindowId(id);
            bestY = r.Y;
        }
        return best;
    }

    // ---- what a test does to the pretend desktop ----

    public WindowId Open(DesktopRect bounds)
    {
        var id = new WindowId(_nextId++);
        _windows[id.Value] = bounds;
        return id;
    }

    public void Move(WindowId id, DesktopRect bounds)
    {
        _windows[id.Value] = bounds;
        WindowMoved?.Invoke(id);
    }

    /// <summary>Closing and minimizing look the same to Lily: the window is gone.</summary>
    public void Close(WindowId id)
    {
        _windows.Remove(id.Value);
        if (_foreground == id) _foreground = WindowId.None;
        WindowGone?.Invoke(id);
    }

    public void Focus(WindowId id)
    {
        _foreground = id;
        ForegroundChanged?.Invoke(id);
    }
}
