using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Weather;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Her wardrobe: which outfit the day, the sky and the user's choices call for (<see cref="Outfits"/>), and when she changes.
/// She changes out of sight when she can (hidden, behind a window, before she comes out of the crystal); if no such moment comes
/// within a few minutes she changes where she stands, behind a sparkle. A choice made by hand takes effect at once. Needs no
/// contract: the calendar is not the user's; the sky is only known under the weather clause anyway.
/// </summary>
public partial class Brain
{
    /// <summary>The outfit rules; null until <see cref="StartOutfits"/> (then she never changes by herself).</summary>
    public Outfits? Wardrobe { get; private set; }

    /// <summary>
    /// The picks as one word: "auto" (she picks by the rules), "own" (her own clothes whatever the day), an outfit picked by
    /// hand, or "custom" (some slots picked).
    /// </summary>
    public string OutfitChoice
    {
        get
        {
            if (_slotPicks.Count == 0) return Outfits.Auto;
            if (!Clothes.Slots.All(s => _slotPicks.ContainsKey(s.Id))) return Custom;
            var items = _slotPicks.Values.Where(v => v != Outfits.Nothing).Distinct().ToArray();
            var key = Clothes.Key(items);
            return key == "" ? Outfits.Own : Wardrobe?.Find(key) != null ? key : Custom;
        }
    }

    public const string Custom = "custom";

    /// <summary>The user's picks by slot: an item or <see cref="Outfits.Nothing"/>; a slot not in it is hers to dress.</summary>
    public IReadOnlyDictionary<string, string> SlotPicks => _slotPicks;
    readonly SortedDictionary<string, string> _slotPicks = new(StringComparer.Ordinal);

    /// <summary>The outfits she may not pick by herself (the user opted out of them).</summary>
    public IReadOnlyCollection<string> OutfitsOff => _outfitsOff;

    /// <summary>Why she wears, or would wear, what she does (for the debug window).</summary>
    public string OutfitWhy { get; private set; } = "";

    /// <summary>The outfit she is waiting to change into (null: none).</summary>
    public string? OutfitPending { get; private set; }

    /// <summary>The choice or an opt-out changed (the tray's ticks follow).</summary>
    public event Action? OutfitChoiceChanged;

    readonly HashSet<string> _outfitsOff = new();
    readonly Outfits.WeatherRun _outfitRun = new();
    string? _outfitFile;
    bool _weatherAsked;                    // the weather has answered (or gone) this run: its outfit may come off
    DateTime? _outfitDate;                 // debug: pretend it is this day
    Timer? _outfitCheck, _outfitPatience;

    const string OutfitSection = "outfit";

    /// <summary>
    /// Gives her the wardrobe (call once she is in the tree): reads the saved choice from <paramref name="settingsFile"/>
    /// (null: nothing is read or saved), dresses her at once and starts looking at the calendar now and then.
    /// </summary>
    public void StartOutfits(Outfits wardrobe, string? settingsFile)
    {
        Wardrobe = wardrobe;
        _outfitFile = settingsFile;
        if (settingsFile != null)
        {
            var cfg = new ConfigFile();
            cfg.Load(settingsFile);
            _slotPicks.Clear();
            if (cfg.HasSectionKey(OutfitSection, "slots"))
                foreach (var pair in cfg.GetValue(OutfitSection, "slots").AsStringArray().Select(p => p.Split('=')))
                {
                    if (pair.Length == 2 && (pair[1] == Outfits.Nothing || Clothes.Find(pair[1])?.Slots.Contains(pair[0]) == true)) _slotPicks[pair[0]] = pair[1];
                }
            else PickWhole(cfg.GetValue(OutfitSection, "wear", Outfits.Auto).AsString());      // (saved before there were slots)
            foreach (var id in cfg.GetValue(OutfitSection, "off", Array.Empty<string>()).AsStringArray()) _outfitsOff.Add(id);
            _outfitRun.Id = cfg.GetValue(OutfitSection, "weather_id", "").AsString();
            DateTime.TryParse(cfg.GetValue(OutfitSection, "weather_since", "").AsString(), System.Globalization.CultureInfo.InvariantCulture, System.Globalization.DateTimeStyles.None, out _outfitRun.Since);
        }
        _outfitCheck = new Timer { OneShot = true };
        AddChild(_outfitCheck);
        _outfitCheck.Timeout += () => { CheckOutfit(); _outfitCheck.Start(wardrobe.CheckSeconds); };
        _outfitPatience = new Timer { OneShot = true };
        AddChild(_outfitPatience);
        _outfitPatience.Timeout += () => ChangeOutfit(WantedOutfit(), true);
        _body.HideMoment += OnOutfitHideMoment;
        _outfitSayLater = new Timer { OneShot = true };
        AddChild(_outfitSayLater);
        _outfitSayLater.Timeout += () => SayOutfit();
        ChangeOutfit(WantedOutfit(), false);
        _outfitStarted = true;
        _outfitCheck.Start(wardrobe.CheckSeconds);
    }

    void ExitOutfits()
    {
        if (Wardrobe != null) _body.HideMoment -= OnOutfitHideMoment;
    }

    void OnOutfitHideMoment(string moment)
    {
        if (moment == "hide") OutfitUnseen();
    }

    /// <summary>The day she signed (her birthday in later years); null while unsigned.</summary>
    DateTime? OutfitSignedOn() =>
        _contract() is { Signed: true } c && c.SignedAt.Length >= 10 && DateTime.TryParse(c.SignedAt[..10], out var d) ? d : null;

    /// <summary>What she should be wearing now ("" = her own clothes).</summary>
    public string WantedOutfit()
    {
        if (Wardrobe == null) return _body.Outfit;
        var choice = OutfitChoice;
        if (choice == Outfits.Own) { OutfitWhy = "her own clothes: picked by hand"; return ""; }
        if (Clothes.Slots.All(s => _slotPicks.ContainsKey(s.Id)))
        {
            OutfitWhy = $"{Wardrobe.Find(choice)?.Name ?? "her things"}: picked by hand";
            return Clothes.Key(_slotPicks.Values.Where(v => v != Outfits.Nothing && Clothes.Installed(v)).Distinct());
        }
        // before the weather has been asked this run, what it last put on her stays as it was
        var known = LastSky.Length > 0 || LastTempC != null;
        var run = known || _weatherAsked ? _outfitRun : new Outfits.WeatherRun { Id = _outfitRun.Id, Since = _outfitRun.Since };
        var before = (run.Id, run.Since);
        var want = Wardrobe.Pick(_outfitDate ?? Now(), LastSky, LastTempC, LastSeaC, OutfitSignedOn(), _outfitsOff, BodySprite.HasOutfit, run, out var why, _slotPicks);
        OutfitWhy = _slotPicks.Count > 0 ? $"{why}; some slots picked by hand" : why;
        if (before != (run.Id, run.Since) && _outfitDate == null && ReferenceEquals(run, _outfitRun)) SaveOutfits();
        return want;
    }

    /// <summary>
    /// Something the choice depends on may have changed (the day, the sky, the contract): if she should wear something else she
    /// changes at the next moment out of sight, or after <see cref="Outfits.PatienceSeconds"/> where she stands.
    /// </summary>
    public void CheckOutfit()
    {
        if (Wardrobe == null || _outfitPatience == null) return;
        var want = WantedOutfit();
        if (want == _body.Outfit) { OutfitPending = null; _outfitPatience.Stop(); return; }
        if (_body.Asleep) { ChangeOutfit(want, false); return; }
        if (OutfitPending == want) return;
        OutfitPending = want;
        _outfitPatience.Start(Wardrobe.PatienceSeconds);
    }

    /// <summary>Nobody can see her right now (hidden, behind a window): a change that was waiting happens.</summary>
    public void OutfitUnseen()
    {
        if (Wardrobe == null) return;
        if (OutfitPending == null) CheckOutfit();          // the day may have turned since the last look
        if (OutfitPending != null || _body.Asleep) ChangeOutfit(WantedOutfit(), false);
    }

    void ChangeOutfit(string want, bool sparkle)
    {
        OutfitPending = null;
        _outfitPatience?.Stop();
        if (want == _body.Outfit) return;
        if (!_body.Wear(want, sparkle)) return;
        Decide($"outfit: {(want == "" ? "her own clothes" : want)} ({OutfitWhy})");
        if (!_outfitStarted) return;                       // dressed before she first appears: nothing to remark on
        if (sparkle) SayOutfit(); else _outfitSayLater?.Start(OutfitSayDelay);     // changed out of sight: she mentions it once she is about again
    }

    /// <summary>Seconds after a change out of sight before she mentions her clothes.</summary>
    public double OutfitSayDelay { get; set; } = 8;

    /// <summary>What she last said about her clothes (for the self-test).</summary>
    public string LastOutfitLine { get; private set; } = "";

    bool _outfitStarted;
    Timer? _outfitSayLater;

    /// <summary>
    /// A line about what she has on (the outfit's `say`, or `own_say`), with a face. Only under a signed contract, like all her
    /// talk; hidden through the tray she keeps it for when she is shown again (<see cref="OutfitSeenAgain"/>).
    /// </summary>
    void SayOutfit(bool always = false)
    {
        _outfitSayLater?.Stop();
        if (Wardrobe == null || Active == null) return;
        if (_body.Asleep) { _outfitOwed = true; return; }
        _outfitOwed = false;
        if (!always && _rng.Randf() >= Wardrobe.SayChance) return;
        var lines = _body.Outfit == "" ? Wardrobe.OwnSay : (Wardrobe.Find(_body.Outfit) ?? Wardrobe.Find(Wardrobe.LastLead))?.Say ?? Array.Empty<string>();
        if (lines.Length == 0) return;
        LastOutfitLine = lines[_rng.RandiRange(0, lines.Length - 1)];
        _bubble.Say(LastOutfitLine);
        Face(_body.Outfit == "" ? "outfit_own" : "outfit");
    }

    bool _outfitOwed;

    /// <summary>She is shown again after being hidden: a change made meanwhile gets its line once she has landed.</summary>
    public void OutfitSeenAgain()
    {
        if (_outfitOwed) _outfitSayLater?.Start(OutfitSayDelay);
    }

    /// <summary>Debug: say a line about what she wears now.</summary>
    public string DebugOutfitSay()
    {
        if (Wardrobe == null) return "no wardrobe in this mode";
        if (Active == null) return "she only talks under a signed contract (or 'pretend')";
        SayOutfit(true);
        return $"said: {LastOutfitLine}";
    }

    /// <summary>The user's pick: "auto", "own" or an outfit. Saved, and she changes at once. False for an unknown outfit.</summary>
    public bool SetOutfitChoice(string choice)
    {
        if (Wardrobe == null) return false;
        if (choice is not (Outfits.Auto or Outfits.Own) && (Wardrobe.Find(choice) == null || !BodySprite.HasOutfit(choice))) return false;
        PickWhole(choice);
        SaveOutfits();
        ChangeOutfit(WantedOutfit(), true);
        OutfitChoiceChanged?.Invoke();
        return true;
    }

    /// <summary>All slots at once: left to her ("auto"), her own, or an outfit's items with the rest empty.</summary>
    void PickWhole(string choice)
    {
        var items = choice == Outfits.Own ? Array.Empty<string>() : Clothes.Set(choice);
        _slotPicks.Clear();
        if (items == null) return;                          // ("auto", or an outfit there is no more)
        foreach (var slot in Clothes.Slots) _slotPicks[slot.Id] = Outfits.Nothing;
        foreach (var id in items)
            if (Clothes.Find(id) is { } item && !Clothes.IsOwn(id))
                foreach (var slot in item.Slots) _slotPicks[slot] = id;
    }

    /// <summary>
    /// The user's pick for one slot: "auto" (hers to dress), <see cref="Outfits.Nothing"/> (empty, or her own) or an item of
    /// that slot, which then takes all of its slots. Saved, and she changes at once. False for something that does not fit.
    /// </summary>
    public bool SetOutfitSlot(string slot, string value)
    {
        if (Wardrobe == null || Clothes.Slots.All(s => s.Id != slot)) return false;
        var item = value is Outfits.Auto or Outfits.Nothing ? null : Clothes.Find(value);
        if (value is not (Outfits.Auto or Outfits.Nothing) && (item == null || !Clothes.Installed(value) || !item.Slots.Contains(slot))) return false;
        var slots = item?.Slots ?? new[] { slot };
        // an item of several slots that loses one of them goes altogether
        foreach (var lost in slots.Select(s => _slotPicks.GetValueOrDefault(s)).Where(v => v != null && Clothes.Find(v)?.Slots.Length > 1).ToArray())
            foreach (var key in _slotPicks.Where(p => p.Value == lost).Select(p => p.Key).ToArray()) _slotPicks.Remove(key);
        foreach (var s in slots)
            if (value == Outfits.Auto) _slotPicks.Remove(s); else _slotPicks[s] = value;
        SaveOutfits();
        ChangeOutfit(WantedOutfit(), true);
        OutfitChoiceChanged?.Invoke();
        return true;
    }

    /// <summary>May she pick this outfit by herself?</summary>
    public bool OutfitAllowed(string id) => !_outfitsOff.Contains(id);

    /// <summary>Opts an outfit out of (or back into) what she picks by herself. Saved; if it changes what she should wear she changes at once.</summary>
    public void SetOutfitAllowed(string id, bool allowed)
    {
        if (Wardrobe?.Find(id) == null || allowed == !_outfitsOff.Contains(id)) return;
        if (allowed) _outfitsOff.Remove(id); else _outfitsOff.Add(id);
        SaveOutfits();
        ChangeOutfit(WantedOutfit(), true);
        OutfitChoiceChanged?.Invoke();
    }

    void SaveOutfits()
    {
        if (_outfitFile == null) return;
        var cfg = new ConfigFile();
        cfg.Load(_outfitFile);
        cfg.SetValue(OutfitSection, "wear", OutfitChoice);
        cfg.SetValue(OutfitSection, "slots", _slotPicks.Select(p => $"{p.Key}={p.Value}").ToArray());
        cfg.SetValue(OutfitSection, "off", _outfitsOff.OrderBy(s => s, StringComparer.Ordinal).ToArray());
        cfg.SetValue(OutfitSection, "weather_id", _outfitRun.Id);
        cfg.SetValue(OutfitSection, "weather_since", _outfitRun.Since.ToString("s", System.Globalization.CultureInfo.InvariantCulture));
        cfg.Save(_outfitFile);
    }

    // ---- debug ----

    /// <summary>Debug: what she wears, what she would pick and why.</summary>
    public string OutfitSummary()
    {
        if (Wardrobe == null) return "no wardrobe in this mode";
        var want = WantedOutfit();
        var day = _outfitDate is { } d ? $"pretending it is {d:yyyy-MM-dd}" : $"today {Now():yyyy-MM-dd}";
        var off = _outfitsOff.Count == 0 ? "none" : string.Join(", ", _outfitsOff.OrderBy(s => s, StringComparer.Ordinal));
        return $"wearing {(_body.Outfit == "" ? "her own clothes" : _body.Outfit)}; choice '{OutfitChoice}'; should wear {(want == "" ? "her own clothes" : want)} ({OutfitWhy}); {day}, sky '{LastSky}'{(LastTempC is { } t ? $", {t:0} degrees" : "")}{(LastSeaC is { } sea ? $", sea {sea:0}" : ", no sea")}, weather outfit '{_outfitRun.Id}' since {_outfitRun.Since:yyyy-MM-dd HH:mm}"
            + $"{(OutfitPending != null ? "; a change is waiting for a moment out of sight" : "")}; opted out: {off}; art installed: {string.Join(", ", BodySprite.InstalledOutfits())}";
    }

    /// <summary>Debug: pretend it is a day on which this outfit is due (null or "": today again). She changes as she would by herself.</summary>
    public string DebugOutfitDay(string? id)
    {
        if (Wardrobe == null) return "no wardrobe in this mode";
        if (string.IsNullOrEmpty(id)) { _outfitDate = null; CheckOutfit(); return "the date is today's again; " + OutfitSummary(); }
        if (Wardrobe.Find(id) is not { } o) return $"no outfit '{id}'";
        var year = Now().Year;
        DateTime? day = o.Dates.Length > 0 ? new DateTime(year, o.Dates[0].From / 100, o.Dates[0].From % 100)
            : o.Easter != null ? Outfits.EasterSunday(year)
            : o.Birthday && OutfitSignedOn() is { } s ? new DateTime(s.Year + 1, s.Month, Math.Min(s.Day, 28))
            : null;
        if (day == null) return o.Birthday ? "her birthday is the day the contract was signed: it is not signed" : $"{o.Name} has no day of its own (sky: {string.Join("/", o.Sky)}{(o.Manual ? "; by hand only" : "")})";
        _outfitDate = day;
        CheckOutfit();
        return $"pretending it is {day:yyyy-MM-dd}; " + OutfitSummary();
    }

    /// <summary>Debug: pretend the weather clause saw this sky. She changes as she would by herself.</summary>
    public string DebugOutfitSky(string sky, double temp, double? sea = null, bool skipHold = true)
    {
        if (Wardrobe == null) return "no wardrobe in this mode";
        LastSky = sky;
        LastTempC = temp;
        LastSeaC = sea;
        _weatherAsked = true;
        if (skipHold) _outfitRun.Since = default;          // (the hold time would make the button do nothing for an hour)
        LastBand = SkyKind.TempBand(temp);
        CheckOutfit();
        // she also says what she would say about it: the sky or the temperature, then what to wear (no quiet time, and the town is a stand-in)
        var line = WeatherLine(sky, LastBand, new WeatherReport("your town", 0, temp, true, sea));
        if (line != null) Say(new[] { line }, "your town", $"{temp:0}");
        return $"pretending the sky is '{sky}' at {temp:0} degrees{(sea is { } w ? $", sea {w:0}" : ", no sea")} (until the weather is asked again); " + OutfitSummary();
    }

    /// <summary>Debug: a change that is waiting happens now, with the sparkle.</summary>
    public string DebugOutfitNow()
    {
        if (Wardrobe == null) return "no wardrobe in this mode";
        var before = _body.Outfit;
        ChangeOutfit(WantedOutfit(), true);
        return before == _body.Outfit ? "nothing to change; " + OutfitSummary() : OutfitSummary();
    }
}
