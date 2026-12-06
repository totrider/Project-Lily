using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;

namespace Lily.Platform;

/// <summary>
/// Which games are the user's, and when each was played last: from the list Steam keeps for the account on this computer
/// (`userdata/&lt;account&gt;/config/localconfig.vdf`, the "apps" part). Only an app's number and its "LastPlayed" time are
/// taken from that file; nothing else in it is kept. Read when first asked and again after Steam has rewritten the file (a
/// file watcher only notes that it changed; nothing is polled). A game that was bought but never installed or started may
/// be missing from the list, so "not in it" means "not known to be yours", never "certainly not yours".
/// Also here: what was put into the cart, as far as that can be known (the cart itself is not on this computer).
/// </summary>
public sealed partial class SteamWatchLog
{
    string _libraryFile = "";
    FileSystemWatcher? _libraryWatcher;
    Dictionary<int, long>? _played;                                                 // app id -> last played (seconds since 1970, 0 = never)
    volatile bool _libraryStale;
    long _firstVisit;

    [GeneratedRegex("\"((?:[^\"\\\\]|\\\\.)*)\"|([{}])")]
    private static partial Regex VdfToken();

    /// <summary>For the debug window.</summary>
    public string LibraryStatus
    {
        get
        {
            if (_libraryFile.Length == 0) return "the account's list of games was not found";
            var played = Played();
            var recent = RecentlyPlayed(1);
            return $"{played.Count} games known as yours" + (recent.Count > 0 ? $"; played last: {(AppName(recent[0]) is { Length: > 0 } n ? n : recent[0].ToString())}" : "");
        }
    }

    void WatchLibrary(bool on)
    {
        _libraryWatcher?.Dispose();
        _libraryWatcher = null;
        _played = null;
        _libraryFile = "";
        if (!on) return;
        try
        {
            _libraryFile = FindLibraryFile();
            if (_libraryFile.Length == 0) return;
            _libraryWatcher = new FileSystemWatcher(Path.GetDirectoryName(_libraryFile)!, Path.GetFileName(_libraryFile))
            {
                NotifyFilter = NotifyFilters.LastWrite | NotifyFilters.Size | NotifyFilters.FileName,
                EnableRaisingEvents = true,
            };
            // on the watcher's thread: only a note that the list is out of date; it is read again when next asked about
            _libraryWatcher.Changed += (_, _) => _libraryStale = true;
            _libraryWatcher.Created += (_, _) => _libraryStale = true;
            _libraryWatcher.Renamed += (_, _) => _libraryStale = true;
        }
        catch (Exception)
        {
            _libraryWatcher?.Dispose();
            _libraryWatcher = null;
        }
    }

    // the account that is logged in (Steam notes it in the registry while it runs), else the one whose list was written last
    string FindLibraryFile()
    {
        var users = Path.Combine(_folder, "userdata");
        if (!Directory.Exists(users)) return "";
        if (OperatingSystem.IsWindows()
            && Microsoft.Win32.Registry.GetValue(@"HKEY_CURRENT_USER\" + SteamKey + @"\ActiveProcess", "ActiveUser", null) is int account && account != 0)
        {
            var file = Path.Combine(users, ((uint)account).ToString(), "config", "localconfig.vdf");
            if (File.Exists(file)) return file;
        }
        var newest = "";
        var when = DateTime.MinValue;
        foreach (var user in Directory.GetDirectories(users))
        {
            var file = Path.Combine(user, "config", "localconfig.vdf");
            if (!File.Exists(file)) continue;
            var written = File.GetLastWriteTimeUtc(file);
            if (written > when) { when = written; newest = file; }
        }
        return newest;
    }

    Dictionary<int, long> Played()
    {
        if (_played != null && !_libraryStale) return _played;
        _libraryStale = false;
        var before = _played;
        try
        {
            if (_libraryFile.Length == 0) return _played = new();
            using var f = new FileStream(_libraryFile, FileMode.Open, System.IO.FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
            using var reader = new StreamReader(f, Encoding.UTF8);
            var read = ReadPlayed(reader.ReadToEnd());
            _played = read.Count > 0 || before == null ? read : before;            // caught half written: keep what was known
        }
        catch (Exception) { _played = before ?? new(); }
        return _played;
    }

    /// <summary>
    /// The games in the text of an account's `localconfig.vdf` (the blocks under UserLocalConfigStore / Software / Valve /
    /// Steam / apps) with the time each was played last (0 = never). Everything else in the text is passed over.
    /// </summary>
    public static Dictionary<int, long> ReadPlayed(string text)
    {
        var found = new Dictionary<int, long>();
        var path = new List<string>();
        string? key = null;
        foreach (Match m in VdfToken().Matches(text))
        {
            if (m.Groups[2].Success)
            {
                if (m.Groups[2].Value == "{")
                {
                    path.Add(key ?? "");
                    if (AppOf(path) is { } opened) found.TryAdd(opened, 0);
                }
                else if (path.Count > 0) path.RemoveAt(path.Count - 1);
                key = null;
                continue;
            }
            var word = m.Groups[1].Value;
            if (key == null) { key = word; continue; }
            if (key == "LastPlayed" && AppOf(path) is { } id && long.TryParse(word, out var when)) found[id] = when;
            key = null;
        }
        return found;

        static int? AppOf(List<string> path)
        {
            if (path.Count != 6 || !int.TryParse(path[5], out var id)) return null;
            return Is(path[0], "UserLocalConfigStore") && Is(path[1], "Software") && Is(path[2], "Valve") && Is(path[3], "Steam") && Is(path[4], "apps") ? id : null;
        }
        static bool Is(string a, string b) => string.Equals(a, b, StringComparison.OrdinalIgnoreCase);
    }

    public bool Owns(int appId) => appId > 0 && (Played().ContainsKey(appId) || AppName(appId).Length > 0);

    public DateTime? LastPlayed(int appId) =>
        Played().TryGetValue(appId, out var when) && when > 0 ? DateTimeOffset.FromUnixTimeSeconds(when).UtcDateTime : null;

    public IReadOnlyList<int> RecentlyPlayed(int count)
    {
        var played = new List<(long When, int Id)>();
        foreach (var (id, when) in Played()) if (when > 0) played.Add((when, id));
        played.Sort((a, b) => b.When.CompareTo(a.When));
        var ids = new List<int>();
        for (var i = 0; i < played.Count && i < count; i++) ids.Add(played[i].Id);
        return ids;
    }

    // ---- the cart ----

    static bool IsCart(string address) => address.StartsWith("store.steampowered.com/cart", StringComparison.OrdinalIgnoreCase);

    /// <summary>
    /// The cart's own contents are not on this computer. What can be known: the cart usually opens right after something
    /// was put into it, so the page of Steam's that was visited just before the cart (within a minute and a half, and after
    /// the watch went on) is looked at, and if it is a game's store page its address is returned; else "". This is the one
    /// place where an entry other than the newest is read, and it is only ever a page of Steam's own store.
    /// </summary>
    string StorePageBefore(long cartVisit)
    {
        try
        {
            var uri = "file:" + _history.Replace('\\', '/').Replace("%", "%25").Replace("?", "%3f").Replace("#", "%23") + "?mode=ro&nolock=1";
            if (Sqlite.sqlite3_open_v2(Encoding.UTF8.GetBytes(uri + "\0"), out var db, Sqlite.OpenReadOnly | Sqlite.OpenUri, IntPtr.Zero) != 0)
            {
                Sqlite.sqlite3_close(db);
                return "";
            }
            try
            {
                const string sql = "select u.url from visits v join urls u on u.id = v.url where v.id < ?1 and v.id > ?2 "
                    + "and v.visit_time > (select visit_time from visits where id = ?1) - 90000000 and ("
                    + "u.url like 'https://store.steampowered.com/%' or u.url like 'https://steamcommunity.com/%' or u.url like 'data:text/html%tracking%') "
                    + "order by v.id desc limit 1";
                if (Sqlite.sqlite3_prepare_v2(db, Encoding.UTF8.GetBytes(sql + "\0"), -1, out var stmt, IntPtr.Zero) != 0) return "";
                try
                {
                    Sqlite.sqlite3_bind_int64(stmt, 1, cartVisit);
                    Sqlite.sqlite3_bind_int64(stmt, 2, _firstVisit);
                    if (Sqlite.sqlite3_step(stmt) != Sqlite.Row) return "";
                    return StorePage(Marshal.PtrToStringUTF8(Sqlite.sqlite3_column_text(stmt, 0)) ?? "");
                }
                finally { Sqlite.sqlite3_finalize(stmt); }
            }
            finally { Sqlite.sqlite3_close(db); }
        }
        catch (Exception) { return ""; }
    }

    /// <summary>The address (without "https://" and anything after ? or #) if it is a game's page in Steam's store, else "".</summary>
    public static string StorePage(string url)
    {
        const string start = "https://store.steampowered.com/app/";
        if (!url.StartsWith(start, StringComparison.OrdinalIgnoreCase)) return "";
        var address = url["https://".Length..];
        var cut = address.IndexOfAny(new[] { '?', '#' });
        return cut >= 0 ? address[..cut] : address;
    }
}
