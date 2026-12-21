using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using Godot;

namespace Lily.Platform;

/// <summary>
/// Windows: where the parts of a program's window are, asked from the helper program `LilyUia.exe` (it uses Windows UI
/// Automation and answers with kinds and rectangles only, never names or text). The helper is started hidden on the first
/// question and runs beside the game, so a slow or stuck program can never hold the game up. Answers arrive in the
/// background and are handed over on the main thread; <see cref="Changed"/> then says which window is known better now.
/// A window is asked about when it is first needed, when it has a new size, and when it comes to the front (a panel may
/// have been opened or closed meanwhile). Nothing here polls.
/// </summary>
public sealed class ElementLookupWindows : IElementLookup, IDisposable
{
    /// <summary>A window comes to the front: asked again at most this often (seconds).</summary>
    public double FrontInterval { get; set; } = 1.5;

    sealed class Entry
    {
        public List<UiElement> Parts = new();     // relative to the window's top-left corner, as it was `Width` x `Height`
        public int Width, Height;
        public bool Known, Pending, AskedTwice, Doubted;
        public double AskedAt = -1e9;
    }

    readonly Func<WindowId, DesktopRect?> _bounds;
    readonly Dictionary<long, Entry> _entries = new();
    readonly string _helperPath;
    Process? _helper;
    bool _broken;
    List<UiElement> _incoming = new();            // filled on the helper's reader thread only

    /// <summary>What is known about this window's parts has changed.</summary>
    public event Action<WindowId>? Changed;

    /// <param name="bounds">The window's bounds now (the platform sensor's), or null if it is gone.</param>
    public ElementLookupWindows(Func<WindowId, DesktopRect?> bounds)
    {
        _bounds = bounds;
        // from source it lies in the project's build folder; in a packaged game, beside the game's own program
        var dev = ProjectSettings.GlobalizePath("res://build/LilyUia.exe");
        _helperPath = System.IO.File.Exists(dev) ? dev : System.IO.Path.Combine(System.IO.Path.GetDirectoryName(OS.GetExecutablePath()) ?? "", "LilyUia.exe");
    }

    /// <summary>For the debug window: whether the helper is there and how many windows it has told us about.</summary>
    public string Status =>
        !System.IO.File.Exists(_helperPath) ? $"the helper program is missing ({_helperPath}): build it with 'dotnet publish -c Release -o ../build' in UiaHelper"
        : _broken ? "the helper program could not be started"
        : _helper == null ? "the helper program has not been needed yet"
        : $"the helper program runs; {_entries.Count} window(s) looked at";

    /// <summary>False if nothing can be found out here (the helper program is missing or does not start).</summary>
    public bool Usable => !_broken && System.IO.File.Exists(_helperPath);

    public bool TryGet(WindowId window, DesktopRect bounds, out IReadOnlyList<UiElement> elements)
    {
        if (!_entries.TryGetValue(window.Value, out var e)) _entries[window.Value] = e = new Entry();
        if (!e.Known || e.Width != bounds.Width || e.Height != bounds.Height) Ask(window, e);
        if (!e.Known) { elements = Array.Empty<UiElement>(); return false; }
        // Placed for the bounds of now. After a resize, until the new answer is here, a part keeps its distance to the nearer
        // edges (a box at the bottom stays at the bottom), so she is not dropped for the blink it takes to ask again.
        var placed = new List<UiElement>(e.Parts.Count);
        foreach (var p in e.Parts)
        {
            var x = p.Left + p.Width / 2 > e.Width / 2 ? p.Left + (bounds.Width - e.Width) : p.Left;
            var y = p.Top + p.Height / 2 > e.Height / 2 ? p.Top + (bounds.Height - e.Height) : p.Top;
            placed.Add(p with { Left = bounds.X + x, Top = bounds.Y + y });
        }
        elements = placed;
        return true;
    }

    /// <summary>A window came to the front: if we look at it at all, look again (a panel may have been opened or closed).</summary>
    public void Touch(WindowId window)
    {
        if (_entries.TryGetValue(window.Value, out var e) && Time.GetTicksMsec() / 1000.0 - e.AskedAt >= FrontInterval) Ask(window, e);
    }

    /// <summary>A window is gone: forget it.</summary>
    public void Forget(WindowId window) => _entries.Remove(window.Value);

    /// <summary>
    /// The window in front now. While one is known, the window in front is looked at again about once a second: the user can
    /// move a panel's edge inside it without the window itself changing size, and a ledge on that panel must follow. Only
    /// windows already looked at are asked, and only the one in front (the one the user can be changing).
    /// </summary>
    public Func<WindowId>? Foreground { get; set; }

    /// <summary>How often the window in front is looked at again (seconds).</summary>
    public double WatchInterval { get; set; } = 1.0;

    bool _watching;

    void StartWatch()
    {
        if (_watching || Engine.GetMainLoop() is not SceneTree tree) return;
        _watching = true;
        void Tick()
        {
            if (Foreground?.Invoke() is { IsNone: false } fg && _entries.TryGetValue(fg.Value, out var e) && e.Known
                && Time.GetTicksMsec() / 1000.0 - e.AskedAt >= WatchInterval * 0.9)
                Ask(fg, e);
            if (!_broken && _helper is not null && Engine.GetMainLoop() is SceneTree t) t.CreateTimer(WatchInterval).Timeout += Tick;
            else _watching = false;
        }
        tree.CreateTimer(WatchInterval).Timeout += Tick;
    }

    void Ask(WindowId window, Entry e)
    {
        if (e.Pending || _broken || !EnsureHelper()) return;
        StartWatch();
        try
        {
            _helper!.StandardInput.WriteLine(window.Value.ToString(CultureInfo.InvariantCulture));
            _helper.StandardInput.Flush();
            e.Pending = true;
            e.AskedAt = Time.GetTicksMsec() / 1000.0;
        }
        catch (Exception) { StopHelper(); }       // it died: started again with the next question
    }

    bool EnsureHelper()
    {
        if (_helper is { HasExited: false }) return true;
        StopHelper();
        if (!System.IO.File.Exists(_helperPath)) return false;
        try
        {
            var p = new Process
            {
                StartInfo = new ProcessStartInfo(_helperPath)
                {
                    UseShellExecute = false, CreateNoWindow = true,
                    RedirectStandardInput = true, RedirectStandardOutput = true,
                },
            };
            p.OutputDataReceived += OnLine;
            p.Start();
            p.BeginOutputReadLine();
            _helper = p;
            return true;
        }
        catch (Exception ex)
        {
            GD.PushWarning($"Lily: the window-parts helper could not be started: {ex.Message}");
            _broken = true;
            return false;
        }
    }

    // on the helper's reader thread
    void OnLine(object sender, DataReceivedEventArgs args)
    {
        var line = args.Data;
        if (string.IsNullOrEmpty(line)) return;
        var f = line.Split(' ');
        if (f[0] == "E" && f.Length == 6
            && int.TryParse(f[2], out var l) && int.TryParse(f[3], out var t) && int.TryParse(f[4], out var w) && int.TryParse(f[5], out var h))
        {
            _incoming.Add(new UiElement(f[1], l, t, w, h));
        }
        else if (f[0] == "END" && f.Length == 2 && long.TryParse(f[1], out var handle))
        {
            var parts = _incoming;
            _incoming = new List<UiElement>();
            Callable.From(() => Arrived(handle, parts)).CallDeferred();     // over to the main thread
        }
    }

    void Arrived(long handle, List<UiElement> parts)
    {
        if (!_entries.TryGetValue(handle, out var e)) return;               // forgotten meanwhile
        e.Pending = false;
        var id = new WindowId(handle);
        if (_bounds(id) is not { } b) { _entries.Remove(handle); return; }
        if (!e.AskedTwice)
        {
            // A program built on a browser engine only starts describing its window when first asked, so the first answer is
            // often thin: ask once more a little later (a one-shot timer).
            e.AskedTwice = true;
            if (Engine.GetMainLoop() is SceneTree tree)
                tree.CreateTimer(3.0).Timeout += () => { if (_entries.TryGetValue(handle, out var again) && again == e) Ask(id, e); };
        }
        if (parts.Count == 0 && e.Known) return;                           // the program did not answer this time: keep what we had
        if (e.Known && !e.Doubted && e.Width == b.Width && e.Height == b.Height && parts.Count * 2 < e.Parts.Count)
        {
            // Far fewer parts than a moment ago in a window of the same size: a busy program sometimes answers with half its
            // window. Not believed at once (she would drop off a ledge that is still there): kept as it was, asked once more.
            e.Doubted = true;
            if (Engine.GetMainLoop() is SceneTree t2)
                t2.CreateTimer(2.0).Timeout += () => { if (_entries.TryGetValue(handle, out var again) && again == e) Ask(id, e); };
            return;
        }
        e.Doubted = false;
        for (var i = 0; i < parts.Count; i++) parts[i] = parts[i] with { Left = parts[i].Left - b.X, Top = parts[i].Top - b.Y };
        var same = e.Known && e.Width == b.Width && e.Height == b.Height && Same(e.Parts, parts);
        e.Parts = parts;
        e.Width = b.Width;
        e.Height = b.Height;
        e.Known = true;
        if (!same) Changed?.Invoke(id);
    }

    static bool Same(List<UiElement> a, List<UiElement> b)
    {
        if (a.Count != b.Count) return false;
        for (var i = 0; i < a.Count; i++) if (a[i] != b[i]) return false;
        return true;
    }

    void StopHelper()
    {
        var p = _helper;
        _helper = null;
        foreach (var e in _entries.Values) e.Pending = false;
        if (p == null) return;
        try { p.OutputDataReceived -= OnLine; if (!p.HasExited) p.Kill(); } catch (Exception) { }
        p.Dispose();
    }

    public void Dispose() => StopHelper();
}
