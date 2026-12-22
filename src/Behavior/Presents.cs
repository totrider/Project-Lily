using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>The December presents as data (assets/data/presents.json): which days have one, what is in them, what she says.</summary>
public sealed class Presents
{
    public int Month { get; private set; } = 12;
    public int SpecialDay { get; private set; } = 24;
    public string[] Wraps { get; private set; } = { "red", "green", "blue" };
    public string SpecialWrap { get; private set; } = "special";
    public int Tugs { get; private set; } = 1;
    public int SpecialTugs { get; private set; } = 4;
    public double DailyLuck { get; private set; } = 2;
    public int SpecialCount { get; private set; } = 12;
    public double SpecialLuck { get; private set; } = 3;
    /// <summary>Rarities (index) the big box holds for certain.</summary>
    public int[] SpecialSure { get; private set; } = { 4, 3, 3 };

    readonly Dictionary<string, string[]> _say = new();

    public bool Special(int day) => day == SpecialDay;
    public int TugsFor(int day) => Math.Max(1, Special(day) ? SpecialTugs : Tugs);
    public string WrapFor(int day) => Special(day) || Wraps.Length == 0 ? SpecialWrap : Wraps[day % Wraps.Length];

    public string Say(string moment, Func<float> roll, int day = 0, int count = 0)
    {
        if (!_say.TryGetValue(moment, out var lines) || lines.Length == 0) return "";
        return lines[Math.Min(lines.Length - 1, (int)(roll() * lines.Length))].Replace("{day}", Ordinal(day)).Replace("{count}", count.ToString());
    }

    static string Ordinal(int n) => n + ((n % 100) is 11 or 12 or 13 ? "th" : (n % 10) switch { 1 => "st", 2 => "nd", 3 => "rd", _ => "th" });

    /// <summary>
    /// What is in the present of <paramref name="day"/>: one find on an ordinary day; in the big box <see cref="SpecialCount"/>,
    /// the sure rarities among them, the best last. Never junk, never a thing she has to make herself.
    /// </summary>
    public List<Finds.Find> Loot(Finds finds, int day, Func<float> roll)
    {
        var among = finds.Categories.Where(c => !c.Made && c.Id != "junk").Select(c => c.Id).ToArray();
        var loot = new List<Finds.Find>();
        var count = Special(day) ? SpecialCount : 1;
        for (var i = 0; i < count; i++)
        {
            var sure = Special(day) && i < SpecialSure.Length ? SpecialSure[i] : (int?)null;
            var find = finds.Pick(roll, not: loot.Count > 0 ? loot[^1].Id : null, rarity: sure, luck: Special(day) ? SpecialLuck : DailyLuck, among: among);
            if (find != null) loot.Add(find);
        }
        return loot.OrderBy(f => f.Rarity).ToList();
    }

    public static Presents Load(string path = "res://assets/data/presents.json")
    {
        var p = new Presents();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return p; }
        var d = parsed.AsGodotDictionary();
        double Num(string key, double fallback) => d.ContainsKey(key) ? d[key].AsDouble() : fallback;
        p.Month = (int)Num("month", p.Month);
        p.SpecialDay = (int)Num("special_day", p.SpecialDay);
        if (d.ContainsKey("wraps")) p.Wraps = d["wraps"].AsGodotArray().Select(v => v.AsString()).ToArray();
        if (d.ContainsKey("special_wrap")) p.SpecialWrap = d["special_wrap"].AsString();
        p.Tugs = (int)Num("tugs", p.Tugs);
        p.SpecialTugs = (int)Num("special_tugs", p.SpecialTugs);
        p.DailyLuck = Num("daily_luck", p.DailyLuck);
        p.SpecialCount = (int)Num("special_count", p.SpecialCount);
        p.SpecialLuck = Num("special_luck", p.SpecialLuck);
        if (d.ContainsKey("special_sure")) p.SpecialSure = d["special_sure"].AsGodotArray().Select(v => (int)v.AsDouble()).ToArray();
        if (d.ContainsKey("say"))
            foreach (var (k, v) in d["say"].AsGodotDictionary())
                p._say[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        return p;
    }
}

/// <summary>
/// Which presents have been opened, in her user data folder; a new year starts a new list. With no path it is kept in memory only
/// (the debug window's pretend date, so trying it out never uses up a real present).
/// </summary>
public sealed class PresentLog
{
    readonly string? _path;
    readonly HashSet<int> _opened = new();
    int _year;

    public PresentLog(string? path = "user://presents.json")
    {
        _path = path;
        if (path == null || !FileAccess.FileExists(path)) return;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) return;
        var d = parsed.AsGodotDictionary();
        if (!d.ContainsKey("year") || !d.ContainsKey("opened")) return;
        _year = (int)d["year"].AsDouble();
        foreach (var v in d["opened"].AsGodotArray()) _opened.Add((int)v.AsDouble());
    }

    public bool Opened(int year, int day) => year == _year && _opened.Contains(day);

    /// <summary>
    /// The days whose present is waiting on <paramref name="today"/>, oldest first (none outside the month). None from before
    /// <paramref name="birthday"/>: arriving on the 10th of December brings the 10th's and those after it.
    /// </summary>
    public List<int> Owed(Presents presents, DateTime today, DateTime birthday)
    {
        if (today.Month != presents.Month || birthday.Date > today.Date) return new List<int>();
        var first = birthday.Year == today.Year && birthday.Month == presents.Month ? birthday.Day : 1;
        var last = Math.Min(today.Day, presents.SpecialDay);
        return Enumerable.Range(first, Math.Max(0, last - first + 1)).Where(d => !Opened(today.Year, d)).ToList();
    }

    public void Mark(int year, int day)
    {
        if (year != _year) { _year = year; _opened.Clear(); }
        _opened.Add(day);
        Save();
    }

    public void Forget()
    {
        _opened.Clear();
        Save();
    }

    void Save()
    {
        if (_path == null) return;
        var days = new Godot.Collections.Array();
        foreach (var d in _opened.OrderBy(d => d)) days.Add(d);
        using var f = FileAccess.Open(_path, FileAccess.ModeFlags.Write);
        f?.StoreString(Json.Stringify(new Godot.Collections.Dictionary { ["year"] = _year, ["opened"] = days }));
    }
}
