using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>
/// What she wears and when: the rules are data (assets/data/outfits.json), this class reads them and picks. It knows nothing of
/// the game: the date, the sky and the day she signed are handed in, so the quiet test can ask about any day.
/// </summary>
public sealed class Outfits
{
    public const string DefaultPath = "res://assets/data/outfits.json";

    /// <summary>What the choice is when she picks by the rules, and when she wears her own clothes whatever the day.</summary>
    public const string Auto = "auto", Own = "own";

    public sealed class Outfit
    {
        public string Id = "", Name = "", When = "";
        public int Priority;
        public (int From, int To)[] Dates = Array.Empty<(int, int)>();       // month * 100 + day
        public (int Before, int After)? Easter;                               // days around Easter Sunday
        public string[] Sky = Array.Empty<string>();
        public bool Birthday, Manual;
        public string[] Say = Array.Empty<string>();                          // what she says when she has put it on
        public string[] Items = Array.Empty<string>();                        // what it is made of (items.json)
        public double? TempBelow, TempAbove, TempOff;                         // on at this cold or colder / this warm or warmer; then on until 'off'
        public double? SeaAbove, SeaOff;                                      // with 'temp_above': the sea must be this warm; then on until 'off'
        public string[] NotSky = Array.Empty<string>();                       // never under these skies
    }

    /// <summary>The weather outfit the weather last put on her ("" = none) and when that last changed: kept between runs.</summary>
    public sealed class WeatherRun
    {
        public string Id = "";
        public DateTime Since;
    }

    public IReadOnlyList<Outfit> All => _all;
    readonly List<Outfit> _all = new();

    /// <summary>After the weather made her change, it cannot make her change again for this long (seconds).</summary>
    public double WeatherHoldSeconds { get; set; } = 3600;
    /// <summary>How often she looks at the calendar (seconds; a one-shot timer).</summary>
    public double CheckSeconds { get; set; } = 1800;
    /// <summary>How long she waits for a moment out of sight before she changes where she stands (seconds).</summary>
    public double PatienceSeconds { get; set; } = 300;

    /// <summary>How often she says something about clothes she has just put on.</summary>
    public float SayChance { get; set; } = 0.7f;
    /// <summary>What she says when she is back in her own clothes.</summary>
    public string[] OwnSay { get; private set; } = Array.Empty<string>();

    public Outfit? Find(string id) => _all.FirstOrDefault(o => o.Id == id);

    public static Outfits Load(string path = DefaultPath)
    {
        var result = new Outfits();
        if (!FileAccess.FileExists(path)) return result;
        var root = Json.ParseString(FileAccess.GetFileAsString(path)).AsGodotDictionary();
        if (root.ContainsKey("settings"))
        {
            var s = root["settings"].AsGodotDictionary();
            if (s.ContainsKey("weather_hold_minutes")) result.WeatherHoldSeconds = s["weather_hold_minutes"].AsDouble() * 60;
            if (s.ContainsKey("check_minutes")) result.CheckSeconds = s["check_minutes"].AsDouble() * 60;
            if (s.ContainsKey("patience_minutes")) result.PatienceSeconds = s["patience_minutes"].AsDouble() * 60;
            if (s.ContainsKey("say_chance")) result.SayChance = (float)s["say_chance"].AsDouble();
        }
        if (root.ContainsKey("own_say")) result.OwnSay = root["own_say"].AsGodotArray().Select(v => v.AsString()).ToArray();
        {
        }
        if (!root.ContainsKey("outfits")) return result;
        foreach (var item in root["outfits"].AsGodotArray())
        {
            var d = item.AsGodotDictionary();
            var o = new Outfit { Id = d["id"].AsString() };
            o.Name = d.ContainsKey("name") ? d["name"].AsString() : o.Id;
            if (d.ContainsKey("when")) o.When = d["when"].AsString();
            o.Priority = d.ContainsKey("priority") ? (int)d["priority"].AsDouble() : 0;
            o.Birthday = d.ContainsKey("birthday") && d["birthday"].AsBool();
            o.Manual = d.ContainsKey("manual") && d["manual"].AsBool();
            if (d.ContainsKey("temp_below")) o.TempBelow = d["temp_below"].AsDouble();
            if (d.ContainsKey("temp_off")) o.TempOff = d["temp_off"].AsDouble();
            if (d.ContainsKey("temp_above")) o.TempAbove = d["temp_above"].AsDouble();
            if (d.ContainsKey("sea_above")) o.SeaAbove = d["sea_above"].AsDouble();
            if (d.ContainsKey("sea_off")) o.SeaOff = d["sea_off"].AsDouble();
            if (d.ContainsKey("not_sky")) o.NotSky = d["not_sky"].AsGodotArray().Select(v => v.AsString()).ToArray();
            if (d.ContainsKey("items")) o.Items = d["items"].AsGodotArray().Select(v => v.AsString()).ToArray();
            if (d.ContainsKey("say")) o.Say = d["say"].AsGodotArray().Select(v => v.AsString()).ToArray();
            if (d.ContainsKey("sky")) o.Sky = d["sky"].AsGodotArray().Select(v => v.AsString()).ToArray();
            if (d.ContainsKey("easter"))
            {
                var e = d["easter"].AsGodotArray();
                o.Easter = ((int)e[0].AsDouble(), (int)e[1].AsDouble());
            }
            if (d.ContainsKey("dates"))
            {
                var spans = new List<(int, int)>();
                foreach (var span in d["dates"].AsGodotArray())
                {
                    var pair = span.AsGodotArray();
                    if (pair.Count == 2 && Day(pair[0].AsString()) is { } from && Day(pair[1].AsString()) is { } to) spans.Add((from, to));
                }
                o.Dates = spans.ToArray();
            }
            result._all.Add(o);
        }
        return result;
    }

    /// <summary>"MM-DD" as month * 100 + day.</summary>
    static int? Day(string text)
    {
        var p = text.Split('-');
        return p.Length == 2 && int.TryParse(p[0], out var m) && int.TryParse(p[1], out var d) ? m * 100 + d : null;
    }

    /// <summary>Easter Sunday of a year (the Gregorian reckoning).</summary>
    public static DateTime EasterSunday(int year)
    {
        int a = year % 19, b = year / 100, c = year % 100, d = b / 4, e = b % 4, f = (b + 8) / 25, g = (b - f + 1) / 3;
        int h = (19 * a + b - d - g + 15) % 30, i = c / 4, k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = (a + 11 * h + 22 * l) / 451;
        int month = (h + l - 7 * m + 114) / 31, day = (h + l - 7 * m + 114) % 31 + 1;
        return new DateTime(year, month, day);
    }

    /// <summary>Is it this outfit's time by the calendar? (Not the sky: see <see cref="SkyCalls"/>.)</summary>
    public static bool DateCalls(Outfit o, DateTime date, DateTime? signedOn)
    {
        var day = date.Month * 100 + date.Day;
        foreach (var (from, to) in o.Dates)
            if (from <= to ? day >= from && day <= to : day >= from || day <= to) return true;
        if (o.Easter is { } e)
        {
            var offset = (date.Date - EasterSunday(date.Year)).Days;
            if (offset >= e.Before && offset <= e.After) return true;
        }
        // her birthday: the day the contract was signed, from the year after
        if (o.Birthday && signedOn is { } s && date.Year > s.Year)
        {
            var feb29 = s.Month == 2 && s.Day == 29 && !DateTime.IsLeapYear(date.Year);
            if (date.Month == s.Month && date.Day == (feb29 ? 28 : s.Day)) return true;
        }
        return false;
    }

    /// <summary>
    /// Does the weather of the moment call for this outfit? Its kind of sky; or cold enough ('temp_below'); or warm enough
    /// ('temp_above') with, if it asks for it, a sea that is warm enough ('sea_above': never away from the coast). Never under a
    /// sky it rules out ('not_sky'). A number that is not known (null) never calls.
    /// </summary>
    public static bool SkyCalls(Outfit o, string sky, double? temp = null, double? sea = null)
    {
        if (Array.IndexOf(o.NotSky, sky) >= 0) return false;
        if (sky.Length > 0 && Array.IndexOf(o.Sky, sky) >= 0) return true;
        if (temp is not { } t) return false;
        if (o.TempBelow is { } below && t <= below) return true;
        return o.TempAbove is { } above && t >= above && (o.SeaAbove is not { } need || sea is { } s && s >= need);
    }

    /// <summary>Worn already, does the weather still not call it off? Each line has a margin ('temp_off', 'sea_off') on the far side.</summary>
    public static bool SkyKeeps(Outfit o, string sky, double? temp, double? sea = null)
    {
        if (Array.IndexOf(o.NotSky, sky) >= 0) return false;
        if (SkyCalls(o, sky, temp, sea)) return true;
        if (temp is not { } t) return false;
        if (o.TempBelow != null && o.TempOff is { } warm && t < warm) return true;
        return o.TempAbove is { } above && t > (o.TempOff ?? above)
            && (o.SeaAbove is not { } need || sea is { } s && s > (o.SeaOff ?? need));
    }

    /// <summary>A weather outfit: the weather decides about it.</summary>
    public static bool ByWeather(Outfit o) => o.Sky.Length > 0 || o.TempBelow != null || o.TempAbove != null;

    /// <summary>
    /// The weather outfit of the moment ("" = none). <paramref name="run"/> is what the weather last put on her and since when: a
    /// change (on, off, another one) is only made <see cref="WeatherHoldSeconds"/> after the last one, and an outfit that is on
    /// stays on inside its own margin (<see cref="SkyKeeps"/>). With no weather known there is none, at once.
    /// </summary>
    public string WeatherPick(DateTime now, string sky, double? temp, double? sea, Func<Outfit, bool> usable, WeatherRun run)
    {
        if (sky.Length == 0 && temp == null) { run.Id = ""; run.Since = default; return ""; }
        var worn = Find(run.Id);
        if (worn != null && !usable(worn)) { worn = null; run.Id = ""; }                 // opted out meanwhile: off at once
        Outfit? want = null;
        if (worn != null && SkyKeeps(worn, sky, temp, sea)) want = worn;
        else
            foreach (var o in _all)
                if (ByWeather(o) && !o.Manual && usable(o) && SkyCalls(o, sky, temp, sea) && (want == null || o.Priority > want.Priority)) want = o;
        var id = want?.Id ?? "";
        if (id == run.Id) return id;
        if ((now - run.Since).TotalSeconds < WeatherHoldSeconds) return run.Id;         // too soon after the last change
        run.Id = id;
        run.Since = now;
        return id;
    }

    /// <summary>A slot the user keeps empty (or, where one must be filled, in her own).</summary>
    public const string Nothing = "none";

    /// <summary>The outfit of highest priority in the last <see cref="Pick"/> that got to put something on ("" = none).</summary>
    public string LastLead { get; private set; } = "";

    /// <summary>
    /// What she would have on, as <see cref="Body.Clothes.Key"/> writes it ("" = her own clothes), and why. Each slot goes to the
    /// user's pick (<paramref name="picks"/>: slot to an item or <see cref="Nothing"/>), else to the outfit of highest priority
    /// that is due and has something for it, else it stays her own. An item of several slots is worn only when it can have them
    /// all. <paramref name="off"/> = outfits the user opted out of; <paramref name="installed"/> = is the art there;
    /// <paramref name="run"/> is updated (see <see cref="WeatherPick"/>).
    /// </summary>
    public string Pick(DateTime now, string sky, double? temp, double? sea, DateTime? signedOn, ICollection<string> off, Func<string, bool> installed, WeatherRun run, out string why,
        IReadOnlyDictionary<string, string>? picks = null)
    {
        bool Usable(Outfit o) => !o.Manual && !off.Contains(o.Id) && installed(o.Id);
        var weather = WeatherPick(now, sky, temp, sea, Usable, run);
        var due = new List<(Outfit Outfit, string Reason)>();
        foreach (var o in _all)
        {
            if (!Usable(o)) continue;
            if (DateCalls(o, now, signedOn)) due.Add((o, "the calendar"));
            else if (o.Id == weather) due.Add((o, $"the weather ({sky}{(temp is { } t ? $", {t:0} degrees" : "")}{(sea is { } w ? $", sea {w:0}" : "")})"));
        }

        var worn = new List<string>();
        var taken = new HashSet<string>();
        if (picks != null)
            foreach (var (slot, id) in picks)
            {
                taken.Add(slot);
                if (id != Nothing && Body.Clothes.Installed(id) && !worn.Contains(id)) worn.Add(id);
            }
        var reasons = new List<string>();
        LastLead = "";
        foreach (var (o, reason) in due.OrderByDescending(d => d.Outfit.Priority))     // (a stable sort: ties keep the list's order)
        {
            var got = false;
            foreach (var id in o.Items)
            {
                if (Body.Clothes.Find(id) is not { } item || item.Slots.Any(taken.Contains)) continue;
                taken.UnionWith(item.Slots);
                worn.Add(id);
                got = true;
            }
            if (!got) continue;
            if (LastLead == "") LastLead = o.Id;
            reasons.Add($"{o.Name}: {reason}");
        }
        why = reasons.Count == 0 ? "nothing calls for an outfit" : string.Join("; ", reasons);
        return Body.Clothes.Key(worn);
    }
}
