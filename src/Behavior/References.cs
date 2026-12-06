using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// Her nods to games, films and running jokes, loaded from assets/data/references.json (words are data, not code).
/// Each entry belongs to one moment ("on": a window coming to the front, a tumble, being picked up, "idle" = out of the blue...),
/// has a franchise and a subtlety tag so the mix can be tuned, and may be tied to a season of the year or to a theme.
/// A theme (darkness, digging, food...) groups lines of any franchise by what they are about: it is on while the window in question
/// has one of its words in the title, or during its hours, and only then do its lines come up.
/// </summary>
public sealed class References
{
    public const string Path = "res://assets/data/references.json";

    /// <summary>One reference. <see cref="Match"/> is only used for "window" entries (same rules as remarks.json); <see cref="Game"/> marks
    /// a window entry about a game (allowed under the games clause alone); <see cref="Mischief"/>, when not empty, limits it to those levels.
    /// <see cref="On"/> may name several moments; <see cref="Theme"/>, when set, is the theme that must be on.</summary>
    public sealed record Entry(string Id, string Franchise, bool Subtle, string[] On, string[] Match, bool Game, string Season, string Theme, string[] Mischief, string[] Say);

    /// <summary>What switches a theme on: words in a window's title or program, and/or hours of the day (from inclusive, to exclusive).</summary>
    public sealed record ThemeRule(string[] Match, (int From, int To)? Hours);

    sealed record Span(int FromMonth, int FromDay, int ToMonth, int ToDay);

    readonly List<Entry> _entries = new();
    readonly Dictionary<string, Span> _seasons = new();
    readonly Dictionary<string, ThemeRule> _themes = new();
    readonly Dictionary<string, string> _last = new();        // moment -> the entry used last, so she does not repeat herself at once

    /// <summary>Chance a reference takes the place of one of her ordinary lines.</summary>
    public double Chance { get; set; } = 0.25;
    /// <summary>Chance she uses a reference when a window that has one comes to the front (else her ordinary remark).</summary>
    public double WindowChance { get; set; } = 0.7;
    /// <summary>How likely the plain quotes and the subtle nods are, relative to each other.</summary>
    public double OvertWeight { get; set; } = 1;
    public double SubtleWeight { get; set; } = 1;
    /// <summary>How much likelier an entry of the season that is on is than one for all year.</summary>
    public double SeasonWeight { get; set; } = 3;
    /// <summary>Chance she uses a reference when a window only fits a theme (no entry of its own).</summary>
    public double ThemeWindowChance { get; set; } = 0.35;
    /// <summary>How much likelier an entry of a theme that is on is than one that fits any time (not for windows).</summary>
    public double ThemeWeight { get; set; } = 3;
    /// <summary>Seconds between remarks out of the blue (the "idle" entries).</summary>
    public (double Min, double Max) MusingSeconds { get; set; } = (600, 1500);
    /// <summary>Debug: behave as if this season were on ("" = none), whatever the date. Null = by the date.</summary>
    public string? SeasonOverride { get; set; }

    public IReadOnlyList<Entry> Entries => _entries;
    public IEnumerable<string> Seasons => _seasons.Keys;
    public IEnumerable<string> Franchises => _entries.Select(e => e.Franchise).Distinct().OrderBy(f => f, StringComparer.OrdinalIgnoreCase);
    public IEnumerable<string> Moments => _entries.SelectMany(e => e.On).Distinct().OrderBy(m => m, StringComparer.Ordinal);
    public IReadOnlyDictionary<string, ThemeRule> Themes => _themes;

    public static References Load(string path = Path)
    {
        var r = new References();
        using var f = FileAccess.Open(path, FileAccess.ModeFlags.Read);
        if (f == null) return r;
        var d = Json.ParseString(f.GetAsText()).AsGodotDictionary();
        if (d == null) return r;
        if (d.ContainsKey("settings"))
        {
            var s = d["settings"].AsGodotDictionary();
            double Num(string key, double fallback) => s.ContainsKey(key) ? s[key].AsDouble() : fallback;
            r.Chance = Num("chance", r.Chance);
            r.WindowChance = Num("window_chance", r.WindowChance);
            r.OvertWeight = Num("overt_weight", r.OvertWeight);
            r.SubtleWeight = Num("subtle_weight", r.SubtleWeight);
            r.SeasonWeight = Num("season_weight", r.SeasonWeight);
            r.ThemeWindowChance = Num("theme_window_chance", r.ThemeWindowChance);
            r.ThemeWeight = Num("theme_weight", r.ThemeWeight);
            if (s.ContainsKey("musing_seconds") && s["musing_seconds"].AsGodotArray() is { Count: 2 } m) r.MusingSeconds = (m[0].AsDouble(), m[1].AsDouble());
        }
        if (d.ContainsKey("seasons"))
            foreach (var (k, v) in d["seasons"].AsGodotDictionary())
            {
                var s = v.AsGodotDictionary();
                if (Day(Text(s, "from")) is { } a && Day(Text(s, "to")) is { } b) r._seasons[k.AsString()] = new Span(a.Month, a.Day, b.Month, b.Day);
            }
        if (d.ContainsKey("themes"))
            foreach (var (k, v) in d["themes"].AsGodotDictionary())
            {
                var t = v.AsGodotDictionary();
                (int, int)? hours = t.ContainsKey("hours") && t["hours"].AsGodotArray() is { Count: 2 } h ? (h[0].AsInt32(), h[1].AsInt32()) : null;
                r._themes[k.AsString()] = new ThemeRule(Strings(t, "match"), hours);
            }
        if (d.ContainsKey("references"))
            foreach (var v in d["references"].AsGodotArray())
            {
                var e = v.AsGodotDictionary();
                var id = Text(e, "id");
                var say = Strings(e, "say");
                if (id.Length == 0 || say.Length == 0) continue;
                // "on" is one moment or a list of them
                var on = e.ContainsKey("on") && e["on"].VariantType == Variant.Type.Array ? Strings(e, "on") : new[] { Text(e, "on") };
                r._entries.Add(new Entry(id, Text(e, "franchise"), Text(e, "subtlety") == "subtle", on, Strings(e, "match"),
                    e.ContainsKey("game") && e["game"].AsBool(), Text(e, "season"), Text(e, "theme"), Strings(e, "mischief"), say));
            }
        return r;
    }

    static string Text(Godot.Collections.Dictionary d, string key) => d.ContainsKey(key) ? d[key].AsString() : "";

    static string[] Strings(Godot.Collections.Dictionary d, string key) =>
        d.ContainsKey(key) ? d[key].AsGodotArray().Select(v => v.AsString()).ToArray() : Array.Empty<string>();

    /// <summary>"MM-DD" as month and day.</summary>
    static (int Month, int Day)? Day(string text)
    {
        var p = text.Split('-');
        return p.Length == 2 && int.TryParse(p[0], out var m) && int.TryParse(p[1], out var d) ? (m, d) : null;
    }

    /// <summary>Is this season on at that date? (A season may run over new year.)</summary>
    public bool InSeason(string season, DateTime date)
    {
        if (SeasonOverride != null) return season == SeasonOverride;
        if (!_seasons.TryGetValue(season, out var s)) return false;
        int day = date.Month * 100 + date.Day, from = s.FromMonth * 100 + s.FromDay, to = s.ToMonth * 100 + s.ToDay;
        return from <= to ? day >= from && day <= to : day >= from || day <= to;
    }

    /// <summary>Is this theme on? Through the window (when its title may be read), or, away from the "window" moment, through the hour.</summary>
    public bool ThemeOn(string theme, string on, DateTime date, WindowInfo? info, bool gamesOnly = false)
    {
        if (!_themes.TryGetValue(theme, out var t)) return false;
        if (!gamesOnly && info is { } w && t.Match.Length > 0 && Remarks.Matches(w, t.Match)) return true;
        if (on == "window" || t.Hours is not { } h) return false;
        return h.From <= h.To ? date.Hour >= h.From && date.Hour < h.To : date.Hour >= h.From || date.Hour < h.To;
    }

    static bool OwnWindow(Entry e, WindowInfo w, bool gamesOnly) => e.Match.Length > 0 && (!gamesOnly || e.Game) && Remarks.Matches(w, e.Match);

    /// <summary>Does an entry name this very window (not only a theme of it)?</summary>
    public bool HasWindowEntry(WindowInfo info, bool gamesOnly = false) => _entries.Any(e => e.On.Contains("window") && OwnWindow(e, info, gamesOnly));

    /// <summary>
    /// A reference for this moment, or null when none fits. <paramref name="roll"/> gives numbers from 0 to 1. For "window" the entry
    /// must match <paramref name="info"/>, by its own words or through its theme; <paramref name="gamesOnly"/> leaves only the entries
    /// about games. For the other moments <paramref name="info"/> is the window in front (when its title may be read): it and the hour
    /// decide which themes are on, and an entry with a theme only comes up while its theme is on.
    /// </summary>
    public Entry? Pick(string on, DateTime date, Func<float> roll, string mischief, WindowInfo? info = null, bool gamesOnly = false)
    {
        var fit = _entries.Where(e => e.On.Contains(on)
            && (e.Season.Length == 0 || InSeason(e.Season, date))
            && (e.Mischief.Length == 0 || e.Mischief.Contains(mischief))
            && (on == "window"
                ? info is { } w && (OwnWindow(e, w, gamesOnly) || (e.Theme.Length > 0 && ThemeOn(e.Theme, on, date, info, gamesOnly)))
                : e.Theme.Length == 0 || ThemeOn(e.Theme, on, date, info, gamesOnly))).ToList();
        if (fit.Count > 1 && _last.TryGetValue(on, out var last)) fit.RemoveAll(e => e.Id == last);
        if (fit.Count == 0) return null;
        double Weight(Entry e) => Math.Max(0, (e.Subtle ? SubtleWeight : OvertWeight) * (e.Season.Length > 0 ? SeasonWeight : 1) * (e.Theme.Length > 0 && on != "window" ? ThemeWeight : 1));
        var at = roll() * fit.Sum(Weight);
        var pick = fit[^1];
        foreach (var e in fit)
        {
            at -= Weight(e);
            if (at < 0) { pick = e; break; }
        }
        _last[on] = pick.Id;
        return pick;
    }
}
