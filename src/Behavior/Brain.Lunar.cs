using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Chinese New Year (assets/data/lunar.json; plan: Design/lunar-new-year.md): from its eve to the Lantern Festival. The days come from
/// <see cref="LunarYear"/>, her lines from references.json (seasons with "lunar" days, entries with an "animal"), the poppers and
/// firework arrows from party.json. Here: the fortune cookies (she has far more of them, their fortunes know the festival and the
/// year's animal, and now and then she opens one for the user), and the words {animal} and {dragon_years} for any line.
/// </summary>
public partial class Brain
{
    /// <summary>The whole festival as a season of references.json.</summary>
    public const string LunarSeason = "lunar_new_year";

    double _lunarLineWeight = 1, _lunarCookie, _lunarCrack, _offerChance;
    string[] _lunarSeasons = Array.Empty<string>(), _lunarFortunes = Array.Empty<string>(), _offerSay = Array.Empty<string>(), _offerDone = Array.Empty<string>();
    readonly Dictionary<string, string[]> _animalFortunes = new();

    /// <summary>What she last read to the user out of a cookie, and how many she has opened for them this run.</summary>
    public string LastOffered { get; private set; } = "";
    public int CookiesOffered { get; private set; }

    public void StartLunar(string path = "res://assets/data/lunar.json")
    {
        if (Json.ParseString(FileAccess.GetFileAsString(path)) is not { VariantType: Variant.Type.Dictionary } parsed) { GD.PushWarning($"Lily: cannot read {path}"); return; }
        var d = parsed.AsGodotDictionary();
        static string[] Lines(Variant v) => v.AsGodotArray().Select(x => x.AsString()).ToArray();
        _lunarSeasons = Lines(d["seasons"]);
        _lunarLineWeight = d["line_weight"].AsDouble();
        var cookies = d["cookies"].AsGodotDictionary();
        _lunarCookie = cookies["chance"].AsDouble();
        _lunarCrack = cookies["crack"].AsDouble();
        _offerChance = cookies["offer_chance"].AsDouble();
        _offerSay = Lines(cookies["offer"]);
        _offerDone = Lines(cookies["done"]);
        _lunarFortunes = Lines(cookies["fortunes"]);
        _animalFortunes.Clear();
        foreach (var (animal, says) in cookies["animal_fortunes"].AsGodotDictionary()) _animalFortunes[animal.AsString()] = Lines(says);
        ReadEnvelope(d["envelope"].AsGodotDictionary());
        ReadLunarShop(d["shop"].AsGodotDictionary());
        ReadLanterns(d["lanterns"].AsGodotDictionary());
        ReadDumplings(d["dumplings"].AsGodotDictionary());
    }

    /// <summary>True from the eve of Chinese New Year to the Lantern Festival (unless the settings sheet says no).</summary>
    public bool LunarFestival => _lunarSeasons.Length > 0 && Refs.InSeason(LunarSeason, Now());

    /// <summary>Whose year it is ("goat").</summary>
    public string YearAnimal => LunarYear.Animal(Now());

    /// <summary>{animal} = whose year it is, {dragon_years} = how long until it is a dragon's ("9 years").</summary>
    public string FillYear(string line)
    {
        if (!line.Contains("{animal}") && !line.Contains("{dragon_years}")) return line;
        var years = LunarYear.YearsUntil("dragon", Now());
        return line.Replace("{animal}", YearAnimal).Replace("{dragon_years}", years == 1 ? "1 year" : $"{years} years");
    }

    /// <summary>How much likelier the festival's own lines are while it is on.</summary>
    double LunarFavour(References.Entry e) => e.Season.Length > 0 && Array.IndexOf(_lunarSeasons, e.Season) >= 0 ? _lunarLineWeight : 1;

    // ---- fortune cookies ----

    // (a chance of nothing stays nothing: the self-tests that are not about cookies)
    double CookieChanceNow => FoodData.CookieChance > 0 && LunarFestival ? Math.Max(FoodData.CookieChance, _lunarCookie) : FoodData.CookieChance;
    double CookieCrackNow => FoodData.CookieCrack > 0 && LunarFestival ? Math.Max(FoodData.CookieCrack, _lunarCrack) : FoodData.CookieCrack;

    /// <summary>What a cookie may say today: during the festival its own fortunes and those of the year's animal.</summary>
    public string[] FortunesNow => !LunarFestival ? FoodData.Fortunes
        : _lunarFortunes.Concat(_animalFortunes.GetValueOrDefault(YearAnimal) ?? Array.Empty<string>()).ToArray();

    string PickFortune(string last)
    {
        var all = FortunesNow;
        if (all.Length > 1) all = all.Where(f => f != last).ToArray();
        return all.Length == 0 ? "" : all[_rng.RandiRange(0, all.Length - 1)];
    }

    /// <summary>After the first popper of the run, the party timer's turn may be a cookie; between the party days it always is.</summary>
    bool CookieTurn => LunarFestival && (!Partying || PoppersPulled > 0 && _rng.Randf() < _offerChance);

    /// <summary>She holds up a fortune cookie, opens it for the user and reads it to them. (She keeps the cookie.) False when she cannot just now.</summary>
    public bool OfferCookie() => CookieWith(_body.ShowProp);

    bool CookieWith(Func<BodyController.PropPlan, bool> start)
    {
        if (_body.Asleep || _offerSay.Length == 0 || BodySprite.FoodPicture(FoodData.Cookie) is not { } picture || PickFortune(LastOffered) is not { Length: > 0 } fortune) return false;
        string One(string[] lines) => lines[_rng.RandiRange(0, lines.Length - 1)];
        var offer = One(_offerSay);
        var read = $"\"{fortune}\"";
        return start(new BodyController.PropPlan(picture, SpeechBubble.ReadTime(offer) + SpeechBubble.ReadTime(read) + 1,
            Shown: () =>
            {
                LastOffered = fortune;
                CookiesOffered++;
                SayWithFace(offer, "outfit");
                SayAfter(read, 10);
                Changed?.Invoke();
            },
            Ended: done => { if (done && _offerDone.Length > 0) SayAfter(One(_offerDone), 8); }));
    }

    // ---- debug ----

    Func<DateTime>? _trueNow;

    /// <summary>
    /// Debug: she takes it for this date (the time of day stays) in everything that goes by the calendar: lines, party, cookies and
    /// clothes. Null = today again. Nothing of it is saved.
    /// </summary>
    public string DebugDate(DateTime? date)
    {
        _trueNow ??= Now;
        _pretendEnvelope = 0;
        if (date != null) _envelopeTimer?.Start(15);
        var real = _trueNow;
        if (date is { } day)
        {
            var shift = day.Date - real().Date;
            Now = () => real() + shift;
            _outfitDate = day.Date;
        }
        else
        {
            Now = real;
            _trueNow = null;
            _outfitDate = null;
            if (_outfitRun.Since > Now()) _outfitRun.Since = default;       // (or the weather could not change her clothes until that day)
        }
        if (Wardrobe != null) CheckOutfit();
        Changed?.Invoke();
        return LunarSummary();
    }

    /// <summary>Debug: a day of the festival (-1 = the eve, 0 = New Year's Day, 14 = the Lantern Festival), the next one there is.</summary>
    public string DebugLunarDay(int day)
    {
        var today = (_trueNow ?? Now)();
        var first = LunarYear.NewYear(today.Year);
        if (first?.AddDays(14) < today.Date) first = LunarYear.NewYear(today.Year + 1);
        return first is { } f ? DebugDate(f.AddDays(day)) : "the calendar does not reach that far";
    }

    /// <summary>Debug: New Year's Day of the next year of this animal.</summary>
    public string DebugAnimalYear(string animal) =>
        LunarYear.NextOf(animal, (_trueNow ?? Now)()) is { } first ? DebugDate(first) : "the calendar does not reach that far";

    /// <summary>Debug: what day she takes it for, whose year it is, and when the next new year is.</summary>
    public string LunarSummary()
    {
        var now = Now();
        var next = LunarYear.NewYear(now.Year) is { } a && a >= now.Date ? a : LunarYear.NewYear(now.Year + 1);
        return $"{(_trueNow != null ? "pretending it is" : "it is")} {now:yyyy-MM-dd}, year of the {YearAnimal} ({FillYear("{dragon_years}")} to a dragon's); "
            + $"festival {(LunarFestival ? $"on, day {LunarYear.Day(now) + 1}" : "off")}, party {(Partying ? "yes" : "no")}; the next new year is {next:yyyy-MM-dd}";
    }

    /// <summary>Debug: one of the festival's lines, or one about the year's animal, that fits the day.</summary>
    public string DebugLunarLine(bool animal)
    {
        var now = Now();
        var all = Refs.Entries.Where(e => e.FitsAnimal(YearAnimal)
            && (animal ? e.Animal.Length > 0 && e.Season.Length == 0 : Array.IndexOf(_lunarSeasons, e.Season) >= 0 && Refs.InSeason(e.Season, now))).ToList();
        return all.Count == 0 ? "none for this day: pretend a day of the festival first" : DebugSay(all[_rng.RandiRange(0, all.Count - 1)], null, "");
    }

    /// <summary>Debug: she opens a cookie for the user now.</summary>
    public string DebugOfferCookie()
    {
        var said = "no fortune cookies in this mode";
        CookieWith(plan => { said = _body.DebugShowProp(plan); return true; });
        return said;
    }
}
