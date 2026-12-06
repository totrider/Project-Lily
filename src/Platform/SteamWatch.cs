using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using Godot;

namespace Lily.Platform;

/// <summary>
/// What Steam's window is showing: its built-in browser (store, community, profile pages) or something else (the library),
/// and what is known about the page. <see cref="Title"/> is the start of the page's title (Steam's log only notes the first
/// ten characters) and is known at once. <see cref="Address"/> and <see cref="FullTitle"/> come a few seconds later, if at
/// all: the page's address without "https://" ("store.steampowered.com/app/123/Name/"), or for a built-in view its route
/// ("/library/app/123"); "" while not known. <see cref="From"/> is only set for the cart: the address of the game's store
/// page that was looked at just before the cart opened (most likely the thing that was just put into it), or "".
/// </summary>
public readonly record struct SteamView(bool Browser, string Title, string Address = "", string FullTitle = "", string From = "");

/// <summary>Follows what the user looks at and plays in Steam. Off until switched on; the game switches it on only while the games clause allows it.</summary>
public interface ISteamWatch : IDisposable
{
    /// <summary>The view changed, or more became known about it (raised on the main thread, only while the watch is on).</summary>
    event Action<SteamView>? Changed;

    /// <summary>A game was started (its app id) or the game being played ended (0). Main thread, only while the watch is on.</summary>
    event Action<int>? PlayingChanged;

    void SetWatch(bool on);

    /// <summary>True if addresses and full titles will follow the first notice of a view (so it is worth waiting for them).</summary>
    bool Detailed { get; }

    /// <summary>The names of the Steam accounts on this computer (to tell "your own pages" from other pages).</summary>
    IReadOnlyList<string> PersonaNames { get; }

    /// <summary>The name of an installed game by its app id, or "".</summary>
    string AppName(int appId);

    /// <summary>
    /// Is this game known to be the user's (installed, or in the list Steam keeps of the account's games on this computer)?
    /// False also means "not known": a game that was bought but never installed or started may be missing.
    /// </summary>
    bool Owns(int appId);

    /// <summary>When the game was last played (UTC), or null: never, or not known.</summary>
    DateTime? LastPlayed(int appId);

    /// <summary>The games played last, newest first (app ids), at most <paramref name="count"/>.</summary>
    IReadOnlyList<int> RecentlyPlayed(int count);
}

/// <summary>A pretend Steam for tests: the test says what Steam shows and plays.</summary>
public sealed class SteamWatchFake : ISteamWatch
{
    public event Action<SteamView>? Changed;
    public event Action<int>? PlayingChanged;
    public bool Watch { get; private set; }
    public void SetWatch(bool on) => Watch = on;
    public bool Detailed { get; set; }
    public List<string> Personas { get; } = new();
    public IReadOnlyList<string> PersonaNames => Personas;
    public Dictionary<int, string> Apps { get; } = new();
    public string AppName(int appId) => Apps.TryGetValue(appId, out var n) ? n : "";
    /// <summary>The games that are the user's, and when each was played last (null = never).</summary>
    public Dictionary<int, DateTime?> Library { get; } = new();
    public bool Owns(int appId) => Library.ContainsKey(appId);
    public DateTime? LastPlayed(int appId) => Library.TryGetValue(appId, out var t) ? t : null;
    public IReadOnlyList<int> RecentlyPlayed(int count)
    {
        var played = new List<int>();
        foreach (var (id, t) in Library) if (t != null) played.Add(id);
        played.Sort((a, b) => Library[b]!.Value.CompareTo(Library[a]!.Value));
        return played.Count > count ? played.GetRange(0, count) : played;
    }
    public void Show(bool browser, string title, string address = "", string fullTitle = "", string from = "") { if (Watch) Changed?.Invoke(new SteamView(browser, title, address, fullTitle, from)); }
    public void Play(int appId) { if (Watch) PlayingChanged?.Invoke(appId); }
    public void Dispose() { }
}

/// <summary>
/// Reads it from what Steam itself writes on this computer; nothing is read from the screen and Steam is not touched.
/// <list type="bullet">
/// <item>Steam's log `logs/webhelper.txt` says at once when its browser is shown or hidden and when a page has loaded (with
/// the first ten characters of the title).</item>
/// <item>The browser's history file (`htmlcache/Default/History` under the user's local data, a Chromium database) has the
/// page's whole address and title about ten seconds later, and for a built-in view the route (which game is selected in the
/// library). Only the newest entry is asked for, and only if it is a page of Steam's own store or community or such a route:
/// whatever else that browser opened (a payment page) is never read.</item>
/// <item>The registry says which game is running (`RunningAppID`).</item>
/// </list>
/// File watchers and a registry change notice tell us when to look (events; nothing is polled). Only what happens after the
/// watch was switched on is read.
/// </summary>
public sealed partial class SteamWatchLog : ISteamWatch
{
    public event Action<SteamView>? Changed;
    public event Action<int>? PlayingChanged;

    readonly string _folder = "";
    readonly string _history = "";
    string LogPath => Path.Combine(_folder, "logs", "webhelper.txt");
    FileSystemWatcher? _watcher, _historyWatcher;
    long _offset;
    string _partial = "";
    SteamView _view = new(false, "");
    long _lastVisit;
    readonly List<string> _personas = new();
    readonly Dictionary<int, string> _appNames = new();
    List<string>? _libraries;
    bool _queued, _historyQueued;

    public IReadOnlyList<string> PersonaNames => _personas;
    public bool Detailed => _historyWatcher != null;

    /// <summary>For the debug window.</summary>
    public string Status => _folder.Length == 0 ? "Steam was not found on this computer"
        : _watcher == null ? "Steam is not being watched (the games clause is off)"
        : $"watching Steam's log{(Detailed ? " and its browser history" : " (its browser history was not found)")}; last seen: {(_view.Browser ? "browser" : "not the browser")}, page '{_view.Title}'"
          + (_view.Address.Length > 0 ? $", {_view.Address}" : "") + $"; playing: {(_playing > 0 ? $"{_playing} {AppName(_playing)}" : "nothing")}";

    [GeneratedRegex(@"SteamBrowser-'([^']*)': (?:WasHidden (\d)|STARTUP LoadEnd)")]
    private static partial Regex BrowserLine();

    [GeneratedRegex("\"PersonaName\"\\s+\"([^\"]+)\"")]
    private static partial Regex PersonaLine();

    [GeneratedRegex("\"path\"\\s+\"([^\"]+)\"")]
    private static partial Regex LibraryLine();

    [GeneratedRegex("\"name\"\\s+\"([^\"]+)\"")]
    private static partial Regex NameLine();

    [GeneratedRegex(@"tracking:[^:]*:(/[^\s<>-]*(?:-[^\s<>-]+)*)-->")]
    private static partial Regex RouteMark();

    const string SteamKey = @"Software\Valve\Steam";

    public SteamWatchLog()
    {
        try
        {
            if (OperatingSystem.IsWindows())
                _folder = Microsoft.Win32.Registry.GetValue(@"HKEY_CURRENT_USER\" + SteamKey, "SteamPath", null) as string ?? "";
            if (_folder.Length > 0 && !Directory.Exists(Path.Combine(_folder, "logs"))) _folder = "";
            var history = Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.LocalApplicationData), "Steam", "htmlcache", "Default", "History");
            if (_folder.Length > 0 && File.Exists(history)) _history = history;
        }
        catch (Exception) { _folder = ""; }
    }

    public void SetWatch(bool on)
    {
        if (on == (_watcher != null) || _folder.Length == 0) return;
        if (!on) { StopWatching(); return; }
        try
        {
            ReadPersonas();
            _offset = File.Exists(LogPath) ? new FileInfo(LogPath).Length : 0;     // only what Steam writes from now on
            _partial = "";
            _watcher = new FileSystemWatcher(Path.Combine(_folder, "logs"), "webhelper.txt")
            {
                NotifyFilter = NotifyFilters.LastWrite | NotifyFilters.Size,
                EnableRaisingEvents = true,
            };
            _watcher.Changed += (_, _) => Queue();
            _watcher.Created += (_, _) => Queue();
        }
        catch (Exception ex)
        {
            GD.PushWarning($"Lily: Steam's log cannot be watched: {ex.Message}");
            StopWatching();
            return;
        }
        try
        {
            if (_history.Length > 0 && NewestVisit(long.MaxValue, anyPage: true) is { } newest)
            {
                _lastVisit = newest.Id;                                             // only what is visited from now on
                _firstVisit = newest.Id;
                _historyWatcher = new FileSystemWatcher(Path.GetDirectoryName(_history)!, "History")
                {
                    NotifyFilter = NotifyFilters.LastWrite | NotifyFilters.Size,
                    EnableRaisingEvents = true,
                };
                _historyWatcher.Changed += (_, _) => QueueHistory();
            }
        }
        catch (Exception ex)
        {
            GD.PushWarning($"Lily: Steam's browser history cannot be read: {ex.Message}");
            _historyWatcher?.Dispose();
            _historyWatcher = null;
        }
        WatchPlaying(true);
        WatchLibrary(true);
    }

    void StopWatching()
    {
        _watcher?.Dispose();
        _watcher = null;
        _historyWatcher?.Dispose();
        _historyWatcher = null;
        WatchPlaying(false);
        WatchLibrary(false);
    }

    // ---- the log: at once, but only the start of a title ----

    // on the file watcher's thread: hand over to the main thread, once per burst of writes
    void Queue()
    {
        lock (this) { if (_queued) return; _queued = true; }
        Callable.From(ReadNew).CallDeferred();
    }

    void ReadNew()
    {
        lock (this) _queued = false;
        if (_watcher == null) return;
        string text;
        try
        {
            using var f = new FileStream(LogPath, FileMode.Open, System.IO.FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
            if (f.Length < _offset) { _offset = 0; _partial = ""; }                 // Steam started a new log
            if (f.Length - _offset > 1_000_000) _offset = f.Length - 1_000_000;     // never wade through an old backlog
            f.Seek(_offset, SeekOrigin.Begin);
            var bytes = new byte[f.Length - _offset];
            var n = f.Read(bytes, 0, bytes.Length);
            _offset += n;
            text = _partial + Encoding.UTF8.GetString(bytes, 0, n);
        }
        catch (Exception) { return; }
        var end = text.LastIndexOf('\n');
        _partial = end < 0 ? text : text[(end + 1)..];
        if (end < 0) return;
        var view = _view;
        foreach (var line in text[..end].Split('\n'))
            if (Parse(line, view) is { } next) view = next;
        if (view == _view) return;
        _view = view;
        Changed?.Invoke(view);
    }

    /// <summary>What one line of the log says about the view, or null if it says nothing. A new page or a change of view forgets the old address.</summary>
    public static SteamView? Parse(string line, SteamView before)
    {
        var m = BrowserLine().Match(line);
        if (!m.Success) return null;
        if (m.Groups[2].Success)
        {
            var browser = m.Groups[2].Value == "0";
            return browser == before.Browser ? before : new SteamView(browser, before.Title);
        }
        var title = m.Groups[1].Value;
        if (title is "data:text/" or "about:blan" or "") return null;
        return title == before.Title && before.Address.Length > 0 ? before : new SteamView(before.Browser, title);
    }

    // ---- the browser's history: the whole address, a little later ----

    void QueueHistory()
    {
        lock (this) { if (_historyQueued) return; _historyQueued = true; }
        Callable.From(ReadHistory).CallDeferred();
    }

    void ReadHistory()
    {
        lock (this) _historyQueued = false;
        if (_historyWatcher == null) return;
        (long Id, string Url, string Title)? found;
        try { found = NewestVisit(_lastVisit, anyPage: false); } catch (Exception) { return; }      // caught mid-write: the next change tells us again
        if (found is not { } visit) return;
        _lastVisit = visit.Id;
        if (Detail(visit.Url, visit.Title, _view) is not { } view) return;
        if (IsCart(view.Address)) view = view with { From = StorePageBefore(visit.Id) };
        if (view == _view) return;
        _view = view;
        Changed?.Invoke(view);
    }

    /// <summary>
    /// The view an entry of the history describes, if it fits what the log said last (an entry is written late: by then the
    /// user may be somewhere else, and then it is not about the view of now). Null if it does not fit or says nothing.
    /// </summary>
    public static SteamView? Detail(string url, string title, SteamView now)
    {
        if (url.StartsWith("data:text/html", StringComparison.Ordinal))
        {
            var m = RouteMark().Match(Uri.UnescapeDataString(url));
            return m.Success && !now.Browser ? now with { Address = m.Groups[1].Value, FullTitle = "" } : null;
        }
        if (!url.StartsWith("https://", StringComparison.Ordinal) || !now.Browser) return null;
        if (title.Length > 0 && now.Title.Length > 0 && !title.StartsWith(now.Title.TrimEnd(), StringComparison.OrdinalIgnoreCase)) return null;
        var address = url["https://".Length..];
        var cut = address.IndexOfAny(new[] { '?', '#' });
        if (cut >= 0) address = address[..cut];
        return now with { Address = address, FullTitle = title };
    }

    /// <summary>
    /// The newest history entry after <paramref name="after"/> that is a page of Steam's store or community or a built-in
    /// view's route (with <paramref name="anyPage"/>: just the newest entry's number, to know where "from now on" begins).
    /// </summary>
    (long Id, string Url, string Title)? NewestVisit(long after, bool anyPage)
    {
        // Steam holds the file locked while it runs: opened read-only without taking part in the locking
        var uri = "file:" + _history.Replace('\\', '/').Replace("%", "%25").Replace("?", "%3f").Replace("#", "%23") + "?mode=ro&nolock=1";
        if (Sqlite.sqlite3_open_v2(Encoding.UTF8.GetBytes(uri + "\0"), out var db, Sqlite.OpenReadOnly | Sqlite.OpenUri, IntPtr.Zero) != 0)
        {
            Sqlite.sqlite3_close(db);
            throw new IOException("the history file cannot be opened");
        }
        try
        {
            var sql = anyPage
                ? "select max(id), '', '' from visits"
                : "select v.id, u.url, u.title from visits v join urls u on u.id = v.url where v.id > ?1 and ("
                  + "u.url like 'https://store.steampowered.com/%' or u.url like 'https://steamcommunity.com/%' or u.url like 'https://checkout.steampowered.com/%' "
                  + "or u.url like 'https://help.steampowered.com/%' or u.url like 'data:text/html%tracking%') "
                  + "and u.url not like '%#scrollTop%' order by v.id desc limit 1";
            if (Sqlite.sqlite3_prepare_v2(db, Encoding.UTF8.GetBytes(sql + "\0"), -1, out var stmt, IntPtr.Zero) != 0) throw new IOException("the history file cannot be read");
            try
            {
                if (!anyPage) Sqlite.sqlite3_bind_int64(stmt, 1, after);
                if (Sqlite.sqlite3_step(stmt) != Sqlite.Row) return null;
                return (Sqlite.sqlite3_column_int64(stmt, 0), Text(stmt, 1), Text(stmt, 2));
            }
            finally { Sqlite.sqlite3_finalize(stmt); }
        }
        finally { Sqlite.sqlite3_close(db); }

        static string Text(IntPtr stmt, int column) => Marshal.PtrToStringUTF8(Sqlite.sqlite3_column_text(stmt, column)) ?? "";
    }

    /// <summary>The database library that comes with Windows 10 and later.</summary>
    static class Sqlite
    {
        public const int OpenReadOnly = 1, OpenUri = 0x40, Row = 100;
        const string Lib = "winsqlite3";
        [DllImport(Lib)] public static extern int sqlite3_open_v2(byte[] filename, out IntPtr db, int flags, IntPtr vfs);
        [DllImport(Lib)] public static extern int sqlite3_close(IntPtr db);
        [DllImport(Lib)] public static extern int sqlite3_prepare_v2(IntPtr db, byte[] sql, int bytes, out IntPtr stmt, IntPtr tail);
        [DllImport(Lib)] public static extern int sqlite3_bind_int64(IntPtr stmt, int index, long value);
        [DllImport(Lib)] public static extern int sqlite3_step(IntPtr stmt);
        [DllImport(Lib)] public static extern long sqlite3_column_int64(IntPtr stmt, int column);
        [DllImport(Lib)] public static extern IntPtr sqlite3_column_text(IntPtr stmt, int column);
        [DllImport(Lib)] public static extern int sqlite3_finalize(IntPtr stmt);
    }

    // ---- the game being played: the registry ----

    int _playing;
    Microsoft.Win32.RegistryKey? _key;
    AutoResetEvent? _keyChanged;
    RegisteredWaitHandle? _keyWait;

    [DllImport("advapi32.dll")]
    static extern int RegNotifyChangeKeyValue(Microsoft.Win32.SafeHandles.SafeRegistryHandle key, bool subtree, uint filter, Microsoft.Win32.SafeHandles.SafeWaitHandle evt, bool asynchronous);

    void WatchPlaying(bool on)
    {
        if (!OperatingSystem.IsWindows()) return;
        _keyWait?.Unregister(null);
        _keyWait = null;
        _keyChanged?.Dispose();
        _keyChanged = null;
        _key?.Dispose();
        _key = null;
        if (!on) return;
        try
        {
            _key = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(SteamKey);
            if (_key == null) return;
            _playing = _key.GetValue("RunningAppID") is int id ? id : 0;            // what runs already is not news
            _keyChanged = new AutoResetEvent(false);
            _keyWait = ThreadPool.RegisterWaitForSingleObject(_keyChanged, (_, _) => Callable.From(ReadPlaying).CallDeferred(), null, Timeout.Infinite, false);
            ArmPlaying();
        }
        catch (Exception) { }
    }

    // asks Windows to signal once when a value of Steam's key changes (0x4 = a value was set, 0x10000000 = not tied to this thread)
    void ArmPlaying()
    {
        if (OperatingSystem.IsWindows() && _key != null && _keyChanged != null)
            RegNotifyChangeKeyValue(_key.Handle, false, 0x4 | 0x10000000, _keyChanged.SafeWaitHandle, true);
    }

    void ReadPlaying()
    {
        if (!OperatingSystem.IsWindows() || _key == null) return;
        ArmPlaying();
        var id = _key.GetValue("RunningAppID") is int v ? v : 0;
        if (id == _playing) return;
        _playing = id;
        PlayingChanged?.Invoke(id);
    }

    // ---- names ----

    void ReadPersonas()
    {
        _personas.Clear();
        try
        {
            var file = Path.Combine(_folder, "config", "loginusers.vdf");
            if (!File.Exists(file)) return;
            foreach (Match m in PersonaLine().Matches(File.ReadAllText(file))) _personas.Add(m.Groups[1].Value);
        }
        catch (Exception) { }
    }

    /// <summary>From the small file Steam keeps beside every installed game.</summary>
    public string AppName(int appId)
    {
        if (appId <= 0 || _folder.Length == 0) return "";
        if (_appNames.TryGetValue(appId, out var known)) return known;
        var name = "";
        try
        {
            if (_libraries == null)
            {
                _libraries = new List<string> { _folder };
                var list = Path.Combine(_folder, "steamapps", "libraryfolders.vdf");
                if (File.Exists(list))
                    foreach (Match m in LibraryLine().Matches(File.ReadAllText(list))) _libraries.Add(m.Groups[1].Value.Replace(@"\\", @"\"));
            }
            foreach (var library in _libraries)
            {
                var manifest = Path.Combine(library, "steamapps", $"appmanifest_{appId}.acf");
                if (!File.Exists(manifest)) continue;
                var m = NameLine().Match(File.ReadAllText(manifest));
                if (m.Success) { name = m.Groups[1].Value; break; }
            }
        }
        catch (Exception) { }
        if (name.Length > 0) _appNames[appId] = name;                              // (an unknown one is asked again: it may be installed later)
        return name;
    }

    public void Dispose() => StopWatching();
}
