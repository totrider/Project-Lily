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
/// A running gag ("gag" + "stages") moves on each time it is told: the count is remembered between runs, and the stage it has reached
/// decides the lines ({n} in them = how many times this makes). Entries with the same gag share one count.
/// </summary>
public sealed class References
{
    public const string Path = "res://assets/data/references.json";

    /// <summary>One reference. <see cref="Match"/> is only used for "window" entries (same rules as remarks.json); <see cref="Game"/> marks
    /// a window entry about a game (allowed under the games clause alone); <see cref="Mischief"/>, when not empty, limits it to those levels.
    /// <see cref="On"/> may name several moments; <see cref="Theme"/>, when set, is the theme that must be on.</summary>
    public sealed record Entry(string Id, string Franchise, bool Subtle, string[] On, string[] Match, bool Game, string Season, string Theme, string[] Mischief, string[] Say)
    {
        /// <summary>The running gag this belongs to; "" = none.</summary>
        public string Gag { get; init; } = "";
        /// <summary>Telling it moves the gag on (false: it only looks at how far the gag is).</summary>
        public bool Counts { get; init; } = true;
        /// <summary>The gag's lines from its nth telling on, in rising order.</summary>
        public (int From, string[] Say)[] Stages { get; init; } = Array.Empty<(int, string[])>();
        /// <summary>The Chinese years it is for ("goat"), or not for ("!dragon"); empty = any year.</summary>
        public string[] Animal { get; init; } = Array.Empty<string>();
        public bool FitsAnimal(string year) => Animal.Length == 0 || Animal.Any(a => a.StartsWith('!') ? a[1..] != year : a == year);
    }

    /// <summary>What switches a theme on: words in a window's title or program, and/or hours of the day (from inclusive, to exclusive).</summary>
    public sealed record ThemeRule(string[] Match, (int From, int To)? Hours);

    sealed record Span(int FromMonth, int FromDay, int ToMonth, int ToDay);

    readonly List<Entry> _entries = new();
    readonly Dictionary<string, Span> _seasons = new();
    readonly Dictionary<string, (int From, int To)> _lunar = new();      // seasons that go by the Chinese new year (LunarYear.Day)
    readonly Dictionary<string, ThemeRule> _themes = new();
    readonly Dictionary<string, string> _last = new();        // moment -> the entry used last, so she does not repeat herself at once

    readonly Dictionary<string, int> _told = new();           // gag -> how many times she has told it
    string _gagFile = "";                                     // "" = the counts are not saved (the self-test)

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
    /// <summary>Whether a season may be on at all (the settings sheet's switches); a debug season does not ask.</summary>
    public Func<string, bool>? SeasonAllowed { get; set; }

    public IReadOnlyList<Entry> Entries => _entries;
    public IEnumerable<string> Seasons => _seasons.Keys.Concat(_lunar.Keys);
    public IEnumerable<string> Franchises => _entries.Select(e => e.Franchise).Distinct().OrderBy(f => f, StringComparer.OrdinalIgnoreCase);
    public IEnumerable<string> Moments => _entries.SelectMany(e => e.On).Distinct().OrderBy(m => m, StringComparer.Ordinal);
    public IReadOnlyDictionary<string, ThemeRule> Themes => _themes;
    /// <summary>Is there any reference for this moment (whatever the season, theme or mischief level)?</summary>
    public bool Has(string moment) => _entries.Any(e => e.On.Contains(moment));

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
                if (s.ContainsKey("lunar") && s["lunar"].AsGodotArray() is { Count: 2 } days) r._lunar[k.AsString()] = (days[0].AsInt32(), days[1].AsInt32());
                else if (Day(Text(s, "from")) is { } a && Day(Text(s, "to")) is { } b) r._seasons[k.AsString()] = new Span(a.Month, a.Day, b.Month, b.Day);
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
                var stages = e.ContainsKey("stages")
                    ? e["stages"].AsGodotArray().Select(x => x.AsGodotDictionary()).Select(x => (x["from"].AsInt32(), Strings(x, "say"))).OrderBy(x => x.Item1).ToArray()
                    : Array.Empty<(int, string[])>();
                if (say.Length == 0 && stages.Length > 0) say = stages[0].Item2;
                if (id.Length == 0 || say.Length == 0) continue;
                // "on" is one moment or a list of them
                var on = e.ContainsKey("on") && e["on"].VariantType == Variant.Type.Array ? Strings(e, "on") : new[] { Text(e, "on") };
                r._entries.Add(new Entry(id, Text(e, "franchise"), Text(e, "subtlety") == "subtle", on, Strings(e, "match"),
                    e.ContainsKey("game") && e["game"].AsBool(), Text(e, "season"), Text(e, "theme"), Strings(e, "mischief"), say)
                    { Gag = Text(e, "gag"), Counts = !e.ContainsKey("counts") || e["counts"].AsBool(), Stages = stages,
                        Animal = e.ContainsKey("animal") && e["animal"].VariantType == Variant.Type.String ? new[] { Text(e, "animal") } : Strings(e, "animal") });
            }
        return r;
    }

    // ---- running gags ----

    public IEnumerable<string> Gags => _entries.Where(e => e.Gag.Length > 0).Select(e => e.Gag).Distinct();

    /// <summary>How many times she has told this gag.</summary>
    public int Told(string gag) => _told.GetValueOrDefault(gag);

    /// <summary>Reads the counts from this file and keeps them there from now on.</summary>
    public References RememberGags(string file)
    {
        _gagFile = file;
        _told.Clear();
        var cfg = new ConfigFile();
        if (cfg.Load(file) == Error.Ok && cfg.HasSection("told"))
            foreach (var gag in cfg.GetSectionKeys("told")) _told[gag] = cfg.GetValue("told", gag).AsInt32();
        return this;
    }

    /// <summary>The entry with the lines for how far its gag is: <paramref name="time"/> = the how manieth telling (0 = the next one). Counts nothing.</summary>
    public Entry AsTold(Entry e, int time = 0)
    {
        if (e.Gag.Length == 0) return e;
        var n = time > 0 ? time : Told(e.Gag) + 1;
        var lines = e.Say;
        foreach (var (from, say) in e.Stages)
            if (from <= n) lines = say;
        return e with { Say = lines.Select(l => l.Replace("{n}", n.ToString())).ToArray() };
    }

    /// <summary>She told it: its gag moves on.</summary>
    public void Count(Entry e)
    {
        if (e.Gag.Length == 0 || !e.Counts) return;
        _told[e.Gag] = Told(e.Gag) + 1;
        SaveGags();
    }

    /// <summary>Every running gag starts from the beginning.</summary>
    public void ForgetGags()
    {
        _told.Clear();
        SaveGags();
    }

    void SaveGags()
    {
        if (_gagFile.Length == 0) return;
        var cfg = new ConfigFile();
        foreach (var (gag, n) in _told) cfg.SetValue("told", gag, n);
        cfg.Save(_gagFile);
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
        if (SeasonAllowed?.Invoke(season) == false) return false;
        if (_lunar.TryGetValue(season, out var days)) return LunarYear.Within(date, days.From, days.To);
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
    /// decide which themes are on, and an entry with a theme only comes up while its theme is on. <paramref name="franchise"/>: only of this one.
    /// <paramref name="favour"/>: how many times likelier an entry is just now.
    /// </summary>
    public Entry? Pick(string on, DateTime date, Func<float> roll, string mischief, WindowInfo? info = null, bool gamesOnly = false, string franchise = "", Func<Entry, double>? favour = null)
    {
        var fit = _entries.Where(e => e.On.Contains(on)
            && (franchise.Length == 0 || e.Franchise == franchise)
            && (e.Season.Length == 0 || InSeason(e.Season, date))
            && e.FitsAnimal(LunarYear.Animal(date))
            && (e.Mischief.Length == 0 || e.Mischief.Contains(mischief))
            && (on == "window"
                ? info is { } w && (OwnWindow(e, w, gamesOnly) || (e.Theme.Length > 0 && ThemeOn(e.Theme, on, date, info, gamesOnly)))
                : e.Theme.Length == 0 || ThemeOn(e.Theme, on, date, info, gamesOnly))).ToList();
        if (fit.Count > 1 && _last.TryGetValue(on, out var last)) fit.RemoveAll(e => e.Id == last);
        if (fit.Count == 0) return null;
        double Weight(Entry e) => Math.Max(0, (e.Subtle ? SubtleWeight : OvertWeight) * (e.Season.Length > 0 ? SeasonWeight : 1) * (e.Theme.Length > 0 && on != "window" ? ThemeWeight : 1) * (favour?.Invoke(e) ?? 1));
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
