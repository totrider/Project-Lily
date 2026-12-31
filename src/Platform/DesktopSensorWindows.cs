using System;
using System.Collections.Generic;
using System.Text;
using static Lily.Platform.NativeWindows;

namespace Lily.Platform;

/// <summary>
/// Windows implementation: window events come from SetWinEventHook (event-driven, no polling).
/// The hook is out-of-context, so callbacks arrive through the main thread's message pump.
/// </summary>
public sealed partial class DesktopSensorWindows : IDesktopSensor
{
    public event Action<WindowId>? WindowMoved;
    public event Action<WindowId>? WindowGone;
    public event Action<WindowId>? ForegroundChanged;
    public event Action? PointerMoved;

    static readonly HashSet<string> IgnoredClasses = new()
    {
        "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Windows.UI.Core.CoreWindow",
    };

    readonly WinEventProc _proc; // kept in a field so the delegate is not collected
    readonly List<IntPtr> _hooks = new();
    readonly uint _ownPid = GetCurrentProcessId();

    public event Action? KeyActivity;
    readonly LowLevelProc _keyProc;
    IntPtr _keyHook;

    public DesktopSensorWindows()
    {
        _proc = OnWinEvent;
        _keyProc = OnKey;
        _grabMouseProc = OnGrabMouse;
        _clickProc = OnClick;
        _grabKeyProc = OnGrabKey;
        _escapeProc = OnEscape;
        _recorderProc = OnRecorderEvent;
    }

    /// <summary>For demo runs that must not touch the real mouse: when set, pointer moves go here and no hooks are installed.</summary>
    public Action<int, int>? PretendCursor { get; set; }

    public void MoveCursor(int x, int y) { if (PretendCursor != null) PretendCursor(x, y); else SetCursorPos(x, y); }

    public event Action? CursorGrabEnded;
    readonly LowLevelProc _grabMouseProc, _grabKeyProc;
    IntPtr _grabMouseHook, _grabKeyHook;

    readonly GrabGuard _guard = new();
    static double Clock => Godot.Time.GetTicksMsec() / 1000.0;

    /// <summary>
    /// Two low-level hooks, installed only while she is holding the pointer: a mouse button going down, and the Escape key
    /// (the only key code ever read). Either one gives the pointer back, and goes no further: the program behind the pointer never
    /// hears of it (<see cref="GrabGuard"/>). So the hooks stay a moment longer, until that button is up again.
    /// </summary>
    public void SetCursorGrab(bool on)
    {
        if (PretendCursor != null) return;
        _guard.On = on;
        if (on && _grabMouseHook == IntPtr.Zero)
        {
            _grabMouseHook = SetWindowsHookExW(WH_MOUSE_LL, _grabMouseProc, GetModuleHandleW(null), 0);
            _grabKeyHook = SetWindowsHookExW(WH_KEYBOARD_LL, _grabKeyProc, GetModuleHandleW(null), 0);
        }
        else if (!on) EndGrabHooks();
    }

    bool _grabHooksWait;

    /// <summary>Takes the hooks out once nothing has to be kept back any more; asks again after the grace time if something has.</summary>
    void EndGrabHooks()
    {
        if (_grabMouseHook == IntPtr.Zero || _guard.On) return;
        if (!_guard.Done(Clock))
        {
            if (_grabHooksWait || Godot.Engine.GetMainLoop() is not Godot.SceneTree tree) return;
            _grabHooksWait = true;
            tree.CreateTimer(GrabGuard.Grace + 0.05, ignoreTimeScale: true).Timeout += () => { _grabHooksWait = false; EndGrabHooks(); };
            return;
        }
        UnhookWindowsHookEx(_grabMouseHook);
        UnhookWindowsHookEx(_grabKeyHook);
        _grabMouseHook = _grabKeyHook = IntPtr.Zero;
    }

    /// <summary>True = the press or release stops here. The event comes after the hook has returned: Windows lets a click through that is held up too long.</summary>
    bool GuardGrab(int button, bool down)
    {
        if (!down) return _guard.Release(button);
        var (swallow, frees) = _guard.Press(button, Clock);
        if (frees) Godot.Callable.From(() => { if (_guard.On) CursorGrabEnded?.Invoke(); }).CallDeferred();
        return swallow;
    }

    IntPtr OnGrabMouse(int code, IntPtr wParam, IntPtr lParam)
    {
        if (code >= 0)
        {
            var (button, down) = wParam.ToInt32() switch
            {
                WM_LBUTTONDOWN => (1, true), WM_LBUTTONUP => (1, false),
                WM_RBUTTONDOWN => (2, true), WM_RBUTTONUP => (2, false),
                WM_MBUTTONDOWN => (3, true), WM_MBUTTONUP => (3, false),
                WM_XBUTTONDOWN => (4, true), WM_XBUTTONUP => (4, false),
                _ => (0, false),
            };
            if (button != 0 && GuardGrab(button, down)) return 1;
        }
        return CallNextHookEx(_grabMouseHook, code, wParam, lParam);
    }

    IntPtr OnGrabKey(int code, IntPtr wParam, IntPtr lParam)
    {
        if (code >= 0 && System.Runtime.InteropServices.Marshal.ReadInt32(lParam) == VK_ESCAPE
            && GuardGrab(VK_ESCAPE, wParam.ToInt32() is WM_KEYDOWN or WM_SYSKEYDOWN)) return 1;
        return CallNextHookEx(_grabKeyHook, code, wParam, lParam);
    }

    public event Action<WindowId, int, int>? WindowClicked;
    readonly LowLevelProc _clickProc;
    IntPtr _clickHook;

    /// <summary>
    /// Low-level mouse hook, installed only while clicks are waited for. It reads where the left button went down and which
    /// window is there, nothing else. The event is handed on after the hook has returned, so the click is not held up.
    /// </summary>
    public void SetClickWatch(bool on)
    {
        if (PretendCursor != null) return;
        if (on && _clickHook == IntPtr.Zero)
            _clickHook = SetWindowsHookExW(WH_MOUSE_LL, _clickProc, GetModuleHandleW(null), 0);
        else if (!on && _clickHook != IntPtr.Zero)
        {
            UnhookWindowsHookEx(_clickHook);
            _clickHook = IntPtr.Zero;
        }
    }

    IntPtr OnClick(int code, IntPtr wParam, IntPtr lParam)
    {
        try
        {
            if (code >= 0 && wParam.ToInt32() == WM_LBUTTONDOWN)
            {
                // MSLLHOOKSTRUCT starts with the point
                var at = new POINT { X = System.Runtime.InteropServices.Marshal.ReadInt32(lParam), Y = System.Runtime.InteropServices.Marshal.ReadInt32(lParam, 4) };
                var root = GetAncestor(WindowFromPoint(at), GA_ROOT).ToInt64();
                if (root != 0) Godot.Callable.From(() => WindowClicked?.Invoke(new WindowId(root), at.X, at.Y)).CallDeferred();
            }
        }
        catch (Exception e)
        {
            Godot.GD.PushError($"DesktopSensorWindows click event failed: {e}");
        }
        return CallNextHookEx(_clickHook, code, wParam, lParam);
    }

    /// <summary>
    /// Low-level keyboard hook, installed only while the typing clause is ticked. It looks at the message type (key down) and
    /// nothing else: the key code in lParam is never read, so no text can be rebuilt from it. Runs on the main thread's message pump.
    /// </summary>
    public void SetKeyWatch(bool on)
    {
        if (on && _keyHook == IntPtr.Zero)
            _keyHook = SetWindowsHookExW(WH_KEYBOARD_LL, _keyProc, GetModuleHandleW(null), 0);
        else if (!on && _keyHook != IntPtr.Zero)
        {
            UnhookWindowsHookEx(_keyHook);
            _keyHook = IntPtr.Zero;
        }
    }

    IntPtr OnKey(int code, IntPtr wParam, IntPtr lParam)
    {
        try
        {
            if (code >= 0 && (wParam.ToInt32() is WM_KEYDOWN or WM_SYSKEYDOWN)) KeyActivity?.Invoke();
        }
        catch (Exception e)
        {
            Godot.GD.PushError($"DesktopSensorWindows key event failed: {e}");
        }
        return CallNextHookEx(_keyHook, code, wParam, lParam);
    }

    public event Action? EscapePressed;
    readonly LowLevelProc _escapeProc;
    IntPtr _escapeHook;

    /// <summary>Low-level keyboard hook, installed only while a menu of hers is open. It asks "is this Escape?" and nothing else.</summary>
    public void SetEscapeWatch(bool on)
    {
        if (on && _escapeHook == IntPtr.Zero)
            _escapeHook = SetWindowsHookExW(WH_KEYBOARD_LL, _escapeProc, GetModuleHandleW(null), 0);
        else if (!on && _escapeHook != IntPtr.Zero)
        {
            UnhookWindowsHookEx(_escapeHook);
            _escapeHook = IntPtr.Zero;
        }
    }

    IntPtr OnEscape(int code, IntPtr wParam, IntPtr lParam)
    {
        if (code >= 0 && wParam.ToInt32() is WM_KEYDOWN or WM_SYSKEYDOWN && System.Runtime.InteropServices.Marshal.ReadInt32(lParam) == VK_ESCAPE)
        {
            Godot.Callable.From(() => EscapePressed?.Invoke()).CallDeferred();      // after the hook has returned: the menu closes and takes the hook away
            return 1;
        }
        return CallNextHookEx(_escapeHook, code, wParam, lParam);
    }

    public void Start()
    {
        foreach (var evt in new[]
        {
            EVENT_SYSTEM_FOREGROUND, EVENT_SYSTEM_MINIMIZESTART,
            EVENT_OBJECT_DESTROY, EVENT_OBJECT_LOCATIONCHANGE,
        })
        {
            var hook = SetWinEventHook(evt, evt, IntPtr.Zero, _proc, 0, 0, WINEVENT_OUTOFCONTEXT | WINEVENT_SKIPOWNPROCESS);
            if (hook != IntPtr.Zero) _hooks.Add(hook);
        }
    }

    void OnWinEvent(IntPtr hook, uint evt, IntPtr hwnd, int idObject, int idChild, uint thread, uint time)
    {
        try
        {
            if (evt == EVENT_OBJECT_LOCATIONCHANGE && idObject == OBJID_CURSOR) { PointerMoved?.Invoke(); return; }     // (the same hook reports the pointer)
            if (hwnd == IntPtr.Zero || idObject != 0 || idChild != 0) return; // window itself only, not caret/cursor/children objects
            var id = new WindowId(hwnd.ToInt64());
            switch (evt)
            {
                case EVENT_OBJECT_LOCATIONCHANGE: WindowMoved?.Invoke(id); break;
                case EVENT_SYSTEM_MINIMIZESTART:
                case EVENT_OBJECT_DESTROY: WindowGone?.Invoke(id); break;
                case EVENT_SYSTEM_FOREGROUND:
                    if (IsIconic(hwnd)) break;                 // focus passing through a window that is being minimized: not a window she should react to
                    _lastForeign = GetAncestor(hwnd, GA_ROOT).ToInt64();
                    ForegroundChanged?.Invoke(id);
                    break;
            }
        }
        catch (Exception e)
        {
            Godot.GD.PushError($"DesktopSensorWindows event failed: {e}");
        }
    }

    public void SetOverlayVisible(long nativeHandle, bool visible) =>
        ShowWindow(new IntPtr(nativeHandle), visible ? SW_SHOWNOACTIVATE : SW_HIDE);

    readonly Dictionary<byte[], IntPtr> _icons = new();       // (made once per picture; the windows only borrow them)

    public void SetWindowIcon(long nativeHandle, byte[] png)
    {
        if (!_icons.TryGetValue(png, out var icon))
            _icons[png] = icon = CreateIconFromResourceEx(png, (uint)png.Length, true, 0x00030000, 0, 0, 0);   // (takes a png as it is, in its own size)
        if (icon == IntPtr.Zero) return;
        SendMessageW(new IntPtr(nativeHandle), WM_SETICON, IntPtr.Zero, icon);        // small
        SendMessageW(new IntPtr(nativeHandle), WM_SETICON, new IntPtr(1), icon);      // big (the taskbar's)
    }

    public void RaiseOverlay(long nativeHandle) =>
        SetWindowPos(new IntPtr(nativeHandle), new IntPtr(-1), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);   // HWND_TOPMOST

    public void PlaceBehind(long nativeHandle, WindowId behind)
    {
        if (behind.IsNone || !IsWindow(new IntPtr(behind.Value))) return;
        // inserting after a non-topmost window takes ours out of the topmost layer and puts it directly below that window
        SetWindowPos(new IntPtr(nativeHandle), new IntPtr(behind.Value), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
    }

    public void RestoreTopmost(long nativeHandle) => RaiseOverlay(nativeHandle);

    public void ConfigureOverlayWindow(long nativeHandle)
    {
        var hwnd = new IntPtr(nativeHandle);
        var style = GetWindowLongPtr(hwnd, GWL_EXSTYLE).ToInt64();
        style |= WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE;
        style &= ~WS_EX_APPWINDOW;
        SetWindowLongPtr(hwnd, GWL_EXSTYLE, new IntPtr(style));
        SetWindowPos(hwnd, IntPtr.Zero, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED);
    }

    public void LetClicksThrough(long nativeHandle)
    {
        // Windows only skips a window in its search for what was clicked when it is both layered and transparent
        var hwnd = new IntPtr(nativeHandle);
        var style = GetWindowLongPtr(hwnd, GWL_EXSTYLE).ToInt64() | WS_EX_LAYERED | WS_EX_TRANSPARENT;
        SetWindowLongPtr(hwnd, GWL_EXSTYLE, new IntPtr(style));
        SetLayeredWindowAttributes(hwnd, 0, 255, LWA_ALPHA);      // a layered window shows nothing until it is told how solid it is
    }

    long _lastForeign;

    /// <summary>
    /// The window in front, never one of her own (the debug window, a menu, herself): while one of those has focus this is the last
    /// window of another program that had it, so what she looks at does not change when the debug window is clicked or minimized.
    /// </summary>
    public WindowId GetForeground()
    {
        var root = GetAncestor(GetForegroundWindow(), GA_ROOT);
        if (root != IntPtr.Zero)
        {
            GetWindowThreadProcessId(root, out var pid);
            if (pid != _ownPid) _lastForeign = root.ToInt64();
        }
        var last = new IntPtr(_lastForeign);
        return _lastForeign != 0 && IsWindow(last) && !IsIconic(last) ? new WindowId(_lastForeign) : WindowId.None;
    }

    public WindowInfo GetInfo(WindowId id)
    {
        var hwnd = new IntPtr(id.Value);
        if (!IsWindow(hwnd)) return new WindowInfo("", "");
        var title = new StringBuilder(256);
        GetWindowTextW(hwnd, title, title.Capacity);
        GetWindowThreadProcessId(hwnd, out var pid);
        var exe = ImagePathOf(pid);
        return new WindowInfo(title.ToString(), System.IO.Path.GetFileNameWithoutExtension(exe), exe);
    }

    /// <summary>The full path of a running program's file, or "".</summary>
    static string ImagePathOf(uint pid)
    {
        var exe = "";
        var proc = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid);
        if (proc != IntPtr.Zero)
        {
            var path = new StringBuilder(520);
            var size = path.Capacity;
            if (QueryFullProcessImageNameW(proc, 0, path, ref size)) exe = path.ToString();
            CloseHandle(proc);
        }
        return exe;
    }

    /// <summary>The file name (no folder, no ".exe") of a running program, or "".</summary>
    static string ProgramOf(uint pid) => System.IO.Path.GetFileNameWithoutExtension(ImagePathOf(pid));

    public bool TryGetBounds(WindowId id, out DesktopRect bounds)
    {
        bounds = default;
        var hwnd = new IntPtr(id.Value);
        if (!IsWindow(hwnd)) return false;
        if (DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, out RECT r, 16) != 0
            && !GetWindowRect(hwnd, out r)) return false;
        bounds = new DesktopRect(r.Left, r.Top, r.Right - r.Left, r.Bottom - r.Top);
        return true;
    }

    public bool IsShellWindow(WindowId id)
    {
        var hwnd = new IntPtr(id.Value);
        if (id.IsNone || !IsWindow(hwnd)) return false;
        var cls = new StringBuilder(64);
        GetClassNameW(hwnd, cls, cls.Capacity);
        return IgnoredClasses.Contains(cls.ToString());
    }

    public WindowId TaskbarAt(int x, int y)
    {
        var found = default(WindowId);
        EnumWindows((hwnd, _) =>
        {
            if (!IsWindowVisible(hwnd)) return true;
            var cls = new StringBuilder(64);
            GetClassNameW(hwnd, cls, cls.Capacity);
            if (cls.ToString() is not ("Shell_TrayWnd" or "Shell_SecondaryTrayWnd")) return true;
            var id = new WindowId(hwnd.ToInt64());
            if (!TryGetBounds(id, out var b) || x < b.X || x >= b.Right || y < b.Y || y >= b.Bottom) return true;
            found = id;
            return false;
        }, IntPtr.Zero);
        return found;
    }

    public bool IsProgramWindow(WindowId id)
    {
        var hwnd = new IntPtr(id.Value);
        if (id.IsNone || !IsWindow(hwnd) || !IsWindowVisible(hwnd) || IsShellWindow(id)) return false;
        if (DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, out int cloaked, 4) == 0 && cloaked != 0) return false;
        if ((GetWindowLongPtr(hwnd, GWL_EXSTYLE).ToInt64() & WS_EX_TOOLWINDOW) != 0) return false;
        return GetWindowTextLengthW(hwnd) > 0;
    }

    public bool IsStandable(WindowId id, int minTopY)
    {
        if (id.IsNone) return false;
        var hwnd = new IntPtr(id.Value);
        if (!IsWindow(hwnd) || !IsWindowVisible(hwnd) || IsIconic(hwnd)) return false;
        if (GetAncestor(hwnd, GA_ROOT) != hwnd) return false;
        GetWindowThreadProcessId(hwnd, out var pid);
        if (pid == _ownPid) return false;
        if (DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, out int cloaked, 4) == 0 && cloaked != 0) return false;
        if ((GetWindowLongPtr(hwnd, GWL_EXSTYLE).ToInt64() & WS_EX_TOOLWINDOW) != 0) return false;
        var cls = new StringBuilder(64);
        GetClassNameW(hwnd, cls, cls.Capacity);
        if (IgnoredClasses.Contains(cls.ToString())) return false;
        if (!TryGetBounds(id, out var b)) return false;
        return b.Width >= 200 && b.Height >= 100 && b.Y >= minTopY;
    }

    public bool IsTopEdgeVisible(WindowId id, int x)
    {
        if (!TryGetBounds(id, out var edge)) return false;
        return IsClearInFront(id, x, edge.Y + 3); // just inside the window's top edge
    }

    public bool IsFullscreen(WindowId id)
    {
        var hwnd = new IntPtr(id.Value);
        if (id.IsNone || !IsWindow(hwnd) || IsShellWindow(id) || !TryGetBounds(id, out var b)) return false;
        var info = new MONITORINFO { Size = System.Runtime.InteropServices.Marshal.SizeOf<MONITORINFO>() };
        if (!GetMonitorInfoW(MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST), ref info)) return false;
        var m = info.Monitor;                     // the whole monitor, not the part left over by the taskbar
        if (b.X > m.Left || b.Y > m.Top || b.Right < m.Right || b.Bottom < m.Bottom) return false;
        // on a monitor without a taskbar a maximized window covers it too: that one still has its title bar
        return (GetWindowLongPtr(hwnd, GWL_STYLE).ToInt64() & WS_CAPTION) != WS_CAPTION;
    }

    public bool IsClearInFront(WindowId id, int x, int y)
    {
        var visible = true;
        EnumWindows((hwnd, _) =>                  // front to back
        {
            if (hwnd.ToInt64() == id.Value) return false;
            if (!IsWindowVisible(hwnd) || IsIconic(hwnd)) return true;
            GetWindowThreadProcessId(hwnd, out var pid);
            if (pid == _ownPid) return true;
            if (DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, out int cloaked, 4) == 0 && cloaked != 0) return true;
            if ((GetWindowLongPtr(hwnd, GWL_EXSTYLE).ToInt64() & WS_EX_TOOLWINDOW) != 0) return true;
            var cls = new StringBuilder(64);
            GetClassNameW(hwnd, cls, cls.Capacity);
            if (IgnoredClasses.Contains(cls.ToString())) return true;
            if (!TryGetBounds(new WindowId(hwnd.ToInt64()), out var b) || x < b.X || x >= b.Right || y < b.Y || y >= b.Bottom) return true;
            visible = false;                      // another window is in front at that point
            return false;
        }, IntPtr.Zero);
        return visible;
    }

    public bool IsCoveredByFullscreen(int x, int y)
    {
        var covered = false;
        EnumWindows((hwnd, _) =>                  // front to back: the first program window at the point decides
        {
            if (!IsWindowVisible(hwnd) || IsIconic(hwnd)) return true;
            GetWindowThreadProcessId(hwnd, out var pid);
            if (pid == _ownPid) return true;
            if (DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, out int cloaked, 4) == 0 && cloaked != 0) return true;
            if ((GetWindowLongPtr(hwnd, GWL_EXSTYLE).ToInt64() & WS_EX_TOOLWINDOW) != 0) return true;
            var cls = new StringBuilder(64);
            GetClassNameW(hwnd, cls, cls.Capacity);
            if (IgnoredClasses.Contains(cls.ToString())) return true;
            var id = new WindowId(hwnd.ToInt64());
            if (!TryGetBounds(id, out var b) || x < b.X || x >= b.Right || y < b.Y || y >= b.Bottom) return true;
            covered = IsFullscreen(id);
            return false;
        }, IntPtr.Zero);
        return covered;
    }

    public string GetWallpaperPath()
    {
        var path = new StringBuilder(520);
        return SystemParametersInfoW(SPI_GETDESKWALLPAPER, (uint)path.Capacity, path, 0) ? path.ToString() : "";
    }

    public IReadOnlyList<WindowId> StandableWindows(int minTopY)
    {
        var found = new List<WindowId>();
        EnumWindows((hwnd, _) =>
        {
            var id = new WindowId(hwnd.ToInt64());
            if (IsStandable(id, minTopY)) found.Add(id);
            return true;
        }, IntPtr.Zero);
        return found;
    }

    public WindowId FindPerchBelow(int feetX, int feetY, int minTopY)
    {
        var found = WindowId.None;
        EnumWindows((hwnd, _) =>
        {
            var id = new WindowId(hwnd.ToInt64());
            if (!IsStandable(id, minTopY) || !TryGetBounds(id, out var b)) return true;
            if (feetX < b.X || feetX > b.Right || b.Y < feetY - 30) return true;
            found = id;
            return false; // EnumWindows runs top of z-order first
        }, IntPtr.Zero);
        return found;
    }

    public void Dispose()
    {
        SetKeyWatch(false);
        SetEscapeWatch(false);
        SetCursorGrab(false);
        SetClickWatch(false);
        StopRecorderWatch();
        foreach (var h in _hooks) UnhookWinEvent(h);
        _hooks.Clear();
        foreach (var icon in _icons.Values) if (icon != IntPtr.Zero) DestroyIcon(icon);
        _icons.Clear();
    }
}
