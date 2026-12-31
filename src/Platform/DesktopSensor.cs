using System;
using System.Collections.Generic;

namespace Lily.Platform;

/// <summary>Opaque id of another program's top-level window (an HWND on Windows).</summary>
public readonly record struct WindowId(long Value)
{
    public bool IsNone => Value == 0;
    public static WindowId None => default;
}

/// <summary>Rectangle in virtual-desktop pixels.</summary>
public readonly record struct DesktopRect(int X, int Y, int Width, int Height)
{
    public int Right => X + Width;
    public int Bottom => Y + Height;
}

/// <summary>
/// The only way the rest of Lily sees or touches the operating system's windows.
/// One implementation per platform; everything else stays platform neutral.
/// All events are raised on the main thread.
/// </summary>
/// <summary>A window's title, its program (file name without folder and ".exe") and, where the platform knows it, the program's full path
/// (only used to tell which game folder it runs from; never shown or sent anywhere).</summary>
public readonly record struct WindowInfo(string Title, string Program, string Path = "");

public interface IDesktopSensor : IDisposable
{
    /// <summary>A window moved, resized, was maximized, or otherwise changed its rectangle.</summary>
    event Action<WindowId>? WindowMoved;

    /// <summary>A window was minimized or destroyed (closed).</summary>
    event Action<WindowId>? WindowGone;

    /// <summary>The foreground window changed.</summary>
    event Action<WindowId>? ForegroundChanged;

    /// <summary>The pointer moved (where to is not part of the event: ask for the position). Raised often: keep handlers light.</summary>
    event Action? PointerMoved;

    /// <summary>
    /// A key went down somewhere. Carries nothing about which key: only that it happened, so callers can see rhythm and never text.
    /// Raised only while <see cref="SetKeyWatch"/> is on.
    /// </summary>
    event Action? KeyActivity;

    /// <summary>Turns the global keyboard watch on or off. It stays off unless the user ticked the typing clause.</summary>
    void SetKeyWatch(bool on);

    /// <summary>Escape was pressed while her menu is open (it is kept from the program behind). Raised only while <see cref="SetEscapeWatch"/> is on.</summary>
    event Action? EscapePressed;

    /// <summary>Starts or stops waiting for the Escape key: a menu of hers never gets the keyboard, so it cannot hear the key itself. On only while one is open.</summary>
    void SetEscapeWatch(bool on);

    /// <summary>Puts the real pointer at a desktop position (she carries it along when she steals it).</summary>
    void MoveCursor(int x, int y);

    /// <summary>
    /// While she holds the pointer, the user can end it at once: a mouse click or the Escape key raises this. Raised only while
    /// <see cref="SetCursorGrab"/> is on.
    /// </summary>
    event Action? CursorGrabEnded;

    /// <summary>Starts or stops watching for the click / Escape that takes the pointer back. Off unless she is holding it.</summary>
    void SetCursorGrab(bool on);

    /// <summary>
    /// A left click on some window, as the top-level window under it and where (desktop px). Raised only while
    /// <see cref="SetClickWatch"/> is on.
    /// </summary>
    event Action<WindowId, int, int>? WindowClicked;

    /// <summary>Starts or stops watching left clicks. Off unless something waits for one (a ranged trap).</summary>
    void SetClickWatch(bool on);

    void Start();

    /// <summary>
    /// One of the watched recording or streaming programs was started, or the last of them was closed (see <see cref="Recorder"/>).
    /// Raised only while <see cref="SetRecorderWatch"/> is on.
    /// </summary>
    event Action? RecorderChanged;

    /// <summary>The program name (no folder, no ".exe") of a watched recording program that is open now, or "" if none is.</summary>
    string Recorder { get; }

    /// <summary>
    /// Watches for these programs (names without folder or ".exe", case ignored) being open: once at once, then as windows appear and
    /// as the programs end. Names are only compared with the list, never kept or handed out. Null or empty: the watch is off.
    /// </summary>
    void SetRecorderWatch(IReadOnlyCollection<string>? programs);

    /// <summary>Makes Lily's own window skip the taskbar and never take focus.</summary>
    void ConfigureOverlayWindow(long nativeHandle);

    /// <summary>
    /// Clicks on this window land on whatever is under it, other programs too, however much of it is let through. (The engine's own
    /// MousePassthrough flag only passes them on to windows of this program.) For good: not for a window that is clickable at times.
    /// </summary>
    void LetClicksThrough(long nativeHandle);

    /// <summary>Puts one of Lily's own windows in front of her other always-on-top windows, without activating it.</summary>
    void RaiseOverlay(long nativeHandle);

    /// <summary>
    /// Puts one of Lily's own windows just behind <paramref name="behind"/> in the z-order (so that window hides her where they overlap),
    /// without activating it. This takes the window out of the always-on-top layer; <see cref="RestoreTopmost"/> brings it back.
    /// </summary>
    void PlaceBehind(long nativeHandle, WindowId behind);

    /// <summary>Puts one of Lily's own windows back into the always-on-top layer, in front of everything (undoes <see cref="PlaceBehind"/>).</summary>
    void RestoreTopmost(long nativeHandle);

    /// <summary>Hides or shows Lily's own window without giving it focus (the engine cannot hide its main window).</summary>
    void SetOverlayVisible(long nativeHandle, bool visible);

    /// <summary>
    /// The picture one of Lily's own windows has on the taskbar and in the window switcher (<paramref name="png"/> = a png file's
    /// bytes). The engine only gives its main window one; the others show the engine's own. Lost when the window is hidden.
    /// </summary>
    void SetWindowIcon(long nativeHandle, byte[] png);

    WindowId GetForeground();

    /// <summary>Title and program of a window. Only asked for when the user ticked a clause that allows it.</summary>
    WindowInfo GetInfo(WindowId id);

    /// <summary>True for the desktop itself and the taskbar (they are "in front" when the user clicks the desktop, but are not programs).</summary>
    bool IsShellWindow(WindowId id);

    /// <summary>The taskbar that covers this point of the desktop, or none. (Each monitor may have a taskbar of its own.)</summary>
    WindowId TaskbarAt(int x, int y);

    /// <summary>
    /// True for a program's own window, the kind the user sees on the taskbar: showing, with a title, and not the desktop, the taskbar,
    /// a system pop-up (start menu, search, notifications) or a helper window a program keeps out of sight. Reads no title or program name.
    /// </summary>
    bool IsProgramWindow(WindowId id);

    /// <summary>Visible rectangle of a window (without invisible resize borders).</summary>
    bool TryGetBounds(WindowId id, out DesktopRect bounds);

    /// <summary>True if Lily may stand on the top edge of this window.</summary>
    bool IsStandable(WindowId id, int minTopY);

    /// <summary>
    /// True if nothing covers the top edge of the window at desktop column <paramref name="x"/>: the first window hit there,
    /// looking from the front, is this one. Lily's own window does not count.
    /// </summary>
    bool IsTopEdgeVisible(WindowId id, int x);

    /// <summary>
    /// True if no other window that is in front of <paramref name="id"/> covers the desktop point (the point may lie outside the
    /// window itself: the space beside it). Lily's own windows do not count.
    /// </summary>
    bool IsClearInFront(WindowId id, int x, int y);

    /// <summary>
    /// True for a full-screen program (a game, a video): the window covers its whole monitor, the taskbar's place included, and has
    /// no title bar. A maximized window is not one; neither are the desktop and the taskbar.
    /// </summary>
    bool IsFullscreen(WindowId id);

    /// <summary>
    /// True if the frontmost program window at this desktop point is a full-screen one (see <see cref="IsFullscreen"/>). Asked for a
    /// point inside the taskbar's strip, it says whether the taskbar is hidden there. The desktop, the taskbar and Lily's own windows
    /// do not count as "in front".
    /// </summary>
    bool IsCoveredByFullscreen(int x, int y);

    /// <summary>File of the desktop wallpaper, or "" if there is none. Used once, for the crystal's colour in the intro.</summary>
    string GetWallpaperPath();

    /// <summary>Every window Lily may stand on (see <see cref="IsStandable"/>), front to back.</summary>
    IReadOnlyList<WindowId> StandableWindows(int minTopY);

    /// <summary>Topmost standable window whose top edge lies at or below feetY and spans feetX.</summary>
    WindowId FindPerchBelow(int feetX, int feetY, int minTopY);
}
