using System;
using System.Collections.Generic;

namespace Lily.Platform;

/// <summary>
/// A place inside a window that Lily may stand on: a horizontal line from <see cref="X"/>, <see cref="Width"/> wide, at
/// <see cref="Y"/> (desktop pixels). <see cref="Key"/> names it within its window and must stay the same while the window is
/// moved or resized. <see cref="Quiet"/> marks a spot where she covers nothing the user needs.
/// </summary>
public readonly record struct LedgeSpot(string Key, int X, int Y, int Width, bool Quiet = false);

/// <summary>Says where the ledges of a window are. Asked when a window is first seen and each time it moves or is resized.</summary>
public interface ILedgeSource
{
    /// <summary>
    /// Adds this window's ledges to <paramref name="into"/>. <paramref name="info"/> gives the window's title and program; it
    /// answers with empty texts while the user has not allowed looking at windows, so call it only if the ledges depend on it.
    /// </summary>
    void AddLedges(WindowId window, DesktopRect bounds, Func<WindowInfo> info, List<LedgeSpot> into);
}

/// <summary>
/// Wraps the platform's sensor and adds ledges inside windows to what Lily can stand on. To everything else a ledge looks like
/// one more window with a top edge: it has an id of its own, bounds (the line, a few pixels high), it moves and goes away with
/// its window, and it can be stood on, climbed, hooked and fallen onto like any top edge. So a maximized program, whose own top
/// edge is no place to stand, can still offer her somewhere to be. Nothing here polls: ledges are worked out when a window is
/// first asked about and again on that window's own move event.
/// </summary>
public sealed class LedgeSensor : IDesktopSensor
{
    /// <summary>The narrowest ledge worth standing on, and the height its bounds are given (it is a line, not a box: nothing hides behind it).</summary>
    public const int MinWidth = 120;
    public const int Thickness = 4;

    sealed class Slot
    {
        public string Key = "";
        public long Id;
        public long Parent;
        public DesktopRect Rect;
        public bool Quiet;
    }

    readonly IDesktopSensor _inner;
    readonly Dictionary<long, List<Slot>> _byParent = new();
    readonly Dictionary<long, Slot> _byId = new();
    readonly Dictionary<(long, string), long> _ids = new();
    readonly Dictionary<long, string> _programs = new();
    long _nextId = -1000;                         // never a real window's id

    public LedgeSensor(IDesktopSensor inner)
    {
        _inner = inner;
        _inner.WindowMoved += OnInnerMoved;
        _inner.WindowGone += OnInnerGone;
        _inner.ForegroundChanged += id => ForegroundChanged?.Invoke(id);
        _inner.PointerMoved += () => PointerMoved?.Invoke();
        _inner.KeyActivity += () => KeyActivity?.Invoke();
        _inner.EscapePressed += () => EscapePressed?.Invoke();
        _inner.CursorGrabEnded += () => CursorGrabEnded?.Invoke();
        _inner.WindowClicked += (id, x, y) => WindowClicked?.Invoke(id, x, y);
        _inner.RecorderChanged += () => RecorderChanged?.Invoke();
    }

    /// <summary>The platform's own sensor underneath.</summary>
    public IDesktopSensor Inner => _inner;

    /// <summary>Where ledges come from. After changing the list, or anything a source depends on, call <see cref="Invalidate"/>.</summary>
    public List<ILedgeSource> Sources { get; } = new();

    /// <summary>
    /// Whether sources may be told a window's title and program. Looking at which programs are open is the user's choice (the
    /// contract's window and game clauses); while this says no, sources get empty texts.
    /// </summary>
    public Func<bool> MayReadWindows { get; set; } = () => false;

    public bool IsLedge(WindowId id) => _byId.ContainsKey(id.Value);

    /// <summary>The window a ledge belongs to (the id itself if it is not a ledge).</summary>
    public WindowId ParentOf(WindowId id) => _byId.TryGetValue(id.Value, out var s) ? new WindowId(s.Parent) : id;

    public bool IsQuiet(WindowId id) => _byId.TryGetValue(id.Value, out var s) && s.Quiet;

    /// <summary>The name a ledge has within its window, or "".</summary>
    public string KeyOf(WindowId id) => _byId.TryGetValue(id.Value, out var s) ? s.Key : "";

    /// <summary>The ledges of one window, as they are now.</summary>
    public IReadOnlyList<WindowId> LedgesOf(WindowId window)
    {
        var found = new List<WindowId>();
        foreach (var s in Ensure(window.Value)) found.Add(new WindowId(s.Id));
        return found;
    }

    /// <summary>
    /// Works every known window's ledges out again (a source was added, or the user changed what may be looked at). Ledges
    /// that are gone are reported as gone, so she drops off them; the ones that stay are reported as moved.
    /// </summary>
    public void Invalidate()
    {
        _programs.Clear();
        foreach (var parent in new List<long>(_byParent.Keys)) Recompute(parent, raise: true);
    }

    /// <summary>Works one window's ledges out again (a source learned something new about it). Unknown windows are left alone.</summary>
    public void Refresh(WindowId window)
    {
        if (_byParent.ContainsKey(window.Value)) Recompute(window.Value, raise: true);
    }

    // ---- working the ledges out ----

    List<Slot> Ensure(long parent) => _byParent.TryGetValue(parent, out var slots) ? slots : Recompute(parent, raise: false);

    WindowInfo InfoFor(long parent)
    {
        if (!MayReadWindows()) return new WindowInfo("", "");
        if (!_programs.TryGetValue(parent, out var program))
        {
            program = _inner.GetInfo(new WindowId(parent)).Program;   // the program of a window does not change: asked once
            _programs[parent] = program;
        }
        return new WindowInfo("", program);                           // sources place ledges by program; titles are not handed out
    }

    List<Slot> Recompute(long parent, bool raise)
    {
        _byParent.TryGetValue(parent, out var old);
        var slots = new List<Slot>();
        var id = new WindowId(parent);
        if (Sources.Count > 0 && _inner.IsStandable(id, int.MinValue) && _inner.TryGetBounds(id, out var b))
        {
            var spots = new List<LedgeSpot>();
            foreach (var source in Sources) source.AddLedges(id, b, () => InfoFor(parent), spots);
            foreach (var spot in spots)
            {
                // kept inside the window; a ledge on the window's own top edge adds nothing
                var x1 = Math.Max(spot.X, b.X);
                var x2 = Math.Min(spot.X + spot.Width, b.Right);
                if (x2 - x1 < MinWidth || spot.Y <= b.Y + Thickness || spot.Y >= b.Bottom || string.IsNullOrEmpty(spot.Key)) continue;
                if (slots.Exists(s => s.Key == spot.Key)) continue;
                if (!_ids.TryGetValue((parent, spot.Key), out var ledgeId)) _ids[(parent, spot.Key)] = ledgeId = _nextId--;
                slots.Add(new Slot { Key = spot.Key, Id = ledgeId, Parent = parent, Quiet = spot.Quiet, Rect = new DesktopRect(x1, spot.Y, x2 - x1, Thickness) });
            }
        }
        if (old != null) foreach (var s in old) _byId.Remove(s.Id);
        foreach (var s in slots) _byId[s.Id] = s;
        if (slots.Count > 0 || _inner.TryGetBounds(id, out _)) _byParent[parent] = slots;
        else _byParent.Remove(parent);
        if (raise && old != null)
            foreach (var s in old)
            {
                if (_byId.ContainsKey(s.Id)) WindowMoved?.Invoke(new WindowId(s.Id));
                else WindowGone?.Invoke(new WindowId(s.Id));
            }
        return slots;
    }

    void OnInnerMoved(WindowId id)
    {
        WindowMoved?.Invoke(id);
        if (_byParent.ContainsKey(id.Value)) Recompute(id.Value, raise: true);
    }

    void OnInnerGone(WindowId id)
    {
        WindowGone?.Invoke(id);
        _programs.Remove(id.Value);
        if (!_byParent.Remove(id.Value, out var slots)) return;
        foreach (var s in slots) _byId.Remove(s.Id);
        foreach (var s in slots) { _ids.Remove((s.Parent, s.Key)); WindowGone?.Invoke(new WindowId(s.Id)); }
    }

    // ---- what Lily asks: ledges answer as windows with a top edge ----

    public event Action<WindowId>? WindowMoved;
    public event Action<WindowId>? WindowGone;
    public event Action<WindowId>? ForegroundChanged;
    public event Action? PointerMoved;
    public event Action? KeyActivity;
    public event Action? EscapePressed;
    public event Action? CursorGrabEnded;
    public event Action<WindowId, int, int>? WindowClicked;

    public bool TryGetBounds(WindowId id, out DesktopRect bounds)
    {
        if (_byId.TryGetValue(id.Value, out var s)) { bounds = s.Rect; return true; }
        return _inner.TryGetBounds(id, out bounds);
    }

    public bool IsStandable(WindowId id, int minTopY)
    {
        if (!_byId.TryGetValue(id.Value, out var s)) return _inner.IsStandable(id, minTopY);
        return s.Rect.Y >= minTopY && _inner.IsStandable(new WindowId(s.Parent), int.MinValue);
    }

    public bool IsTopEdgeVisible(WindowId id, int x)
    {
        if (!_byId.TryGetValue(id.Value, out var s)) return _inner.IsTopEdgeVisible(id, x);
        return _inner.IsClearInFront(new WindowId(s.Parent), x, s.Rect.Y + 3);
    }

    public bool IsClearInFront(WindowId id, int x, int y) => _inner.IsClearInFront(ParentOf(id), x, y);

    public IReadOnlyList<WindowId> StandableWindows(int minTopY)
    {
        var found = new List<WindowId>();
        var all = _inner.StandableWindows(int.MinValue);              // front to back; a window too high to stand on may still have ledges
        foreach (var id in all)
        {
            if (_inner.IsStandable(id, minTopY)) found.Add(id);
            foreach (var s in Ensure(id.Value)) if (s.Rect.Y >= minTopY) found.Add(new WindowId(s.Id));
        }
        if (_byParent.Count > all.Count + 8) Prune(all);
        return found;
    }

    /// <summary>Forgets windows that went away without a word (no event reached us).</summary>
    void Prune(IReadOnlyList<WindowId> alive)
    {
        var keep = new HashSet<long>();
        foreach (var id in alive) keep.Add(id.Value);
        foreach (var parent in new List<long>(_byParent.Keys))
        {
            if (keep.Contains(parent)) continue;
            foreach (var s in _byParent[parent]) { _byId.Remove(s.Id); _ids.Remove((s.Parent, s.Key)); }
            _byParent.Remove(parent);
            _programs.Remove(parent);
        }
    }

    public WindowId FindPerchBelow(int feetX, int feetY, int minTopY)
    {
        // the highest edge at or below her feet wins: a window's own top edge (the platform's answer) or a ledge that can be seen there
        var best = _inner.FindPerchBelow(feetX, feetY, minTopY);
        var bestY = !best.IsNone && _inner.TryGetBounds(best, out var bb) ? bb.Y : int.MaxValue;
        if (!best.IsNone && !_inner.IsTopEdgeVisible(best, feetX))
        {
            // the platform's pick is behind another window there (it does not look at what covers an edge): an edge nobody can see is
            // no place to land, or she would stand in the middle of the window in front. The highest edge that can be seen, then.
            best = WindowId.None;
            bestY = int.MaxValue;
            foreach (var id in _inner.StandableWindows(minTopY))
            {
                if (!_inner.TryGetBounds(id, out var r) || feetX < r.X || feetX > r.Right || r.Y < feetY || r.Y >= bestY) continue;
                if (!_inner.IsTopEdgeVisible(id, feetX)) continue;
                best = id;
                bestY = r.Y;
            }
        }
        foreach (var id in _inner.StandableWindows(int.MinValue))
            foreach (var s in Ensure(id.Value))
            {
                var r = s.Rect;
                if (r.Y < minTopY || r.Y < feetY || r.Y >= bestY || feetX < r.X || feetX > r.Right) continue;
                if (!_inner.IsClearInFront(id, feetX, r.Y + 3)) continue;
                best = new WindowId(s.Id);
                bestY = r.Y;
            }
        return best;
    }

    public WindowInfo GetInfo(WindowId id) => _inner.GetInfo(ParentOf(id));
    public bool IsShellWindow(WindowId id) => !IsLedge(id) && _inner.IsShellWindow(id);
    public bool IsProgramWindow(WindowId id) => _inner.IsProgramWindow(ParentOf(id));
    public bool IsFullscreen(WindowId id) => !IsLedge(id) && _inner.IsFullscreen(id);
    public void PlaceBehind(long nativeHandle, WindowId behind) => _inner.PlaceBehind(nativeHandle, ParentOf(behind));

    // ---- passed straight on ----

    public void SetKeyWatch(bool on) => _inner.SetKeyWatch(on);
    public void SetEscapeWatch(bool on) => _inner.SetEscapeWatch(on);
    public event Action? RecorderChanged;
    public string Recorder => _inner.Recorder;
    public void SetRecorderWatch(IReadOnlyCollection<string>? programs) => _inner.SetRecorderWatch(programs);
    public void MoveCursor(int x, int y) => _inner.MoveCursor(x, y);
    public void SetCursorGrab(bool on) => _inner.SetCursorGrab(on);
    public void SetClickWatch(bool on) => _inner.SetClickWatch(on);
    public void Start() => _inner.Start();
    public void ConfigureOverlayWindow(long nativeHandle) => _inner.ConfigureOverlayWindow(nativeHandle);
    public void LetClicksThrough(long nativeHandle) => _inner.LetClicksThrough(nativeHandle);
    public void RaiseOverlay(long nativeHandle) => _inner.RaiseOverlay(nativeHandle);
    public void SetWindowIcon(long nativeHandle, byte[] png) => _inner.SetWindowIcon(nativeHandle, png);
    public void RestoreTopmost(long nativeHandle) => _inner.RestoreTopmost(nativeHandle);
    public void SetOverlayVisible(long nativeHandle, bool visible) => _inner.SetOverlayVisible(nativeHandle, visible);
    public WindowId GetForeground() => _inner.GetForeground();
    public bool IsCoveredByFullscreen(int x, int y) => _inner.IsCoveredByFullscreen(x, y);
    public string GetWallpaperPath() => _inner.GetWallpaperPath();
    public WindowId TaskbarAt(int x, int y) => _inner.TaskbarAt(x, y);
    public void Dispose() => _inner.Dispose();
}
