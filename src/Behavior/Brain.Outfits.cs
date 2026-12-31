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
    /// "auto" (an outfit of the day or the weather when one is due, else her main outfit), "own" (always her main outfit) or an
    /// outfit put on by hand.
    /// </summary>
    public string OutfitChoice { get; private set; } = Outfits.Auto;

    /// <summary>How many outfits of her own she keeps; one of them is the main one.</summary>
    public const int MainSets = 3;
    public static string MainId(int index) => $"main{index + 1}";
    static bool IsMain(string id) => Enumerable.Range(0, MainSets).Any(i => MainId(i) == id);

    /// <summary>Which of her own outfits (0 to <see cref="MainSets"/> - 1) she wears when nothing else calls.</summary>
    public int MainOutfit { get; private set; }

    /// <summary>Her own outfits, and the ones of the rules the user has changed: outfit id to its items.</summary>
    readonly SortedDictionary<string, List<string>> _sets = new(StringComparer.Ordinal);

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

    // wings, halo and the looks of her bow are pieces of an outfit too (ids of cosmetics in its list), apart from the clothes and their slots
    string _wantedSet = "", _wornSet = "";          // the outfit the last WantedOutfit meant, and the one she has on

    /// <summary>The wings or halo an outfit has (null: none, or she does not own them).</summary>
    public string? OutfitCosmetic(string id, string slot) =>
        OutfitItems(id).FirstOrDefault(i => Finds.CosmeticById(i)?.Slot == slot && Collection.HasPerk(i));

    bool CosmeticsDiffer() => OutfitCosmetic(_wantedSet, "wings") != WornCosmetic("wings") || OutfitCosmetic(_wantedSet, "halo") != WornCosmetic("halo")
        || GearArt.Slots.Any(s => OutfitGear(_wantedSet, s) != WornGear(s));

    /// <summary>The bow or string that goes with an outfit: its own, else the main outfit's, else what she has had from the start.</summary>
    public string OutfitGear(string id, string slot) =>
        OutfitCosmetic(id, slot) ?? OutfitCosmetic(MainId(MainOutfit), slot) ?? GearArt.Own(slot);

    /// <summary>The bow or string she uses now.</summary>
    public string WornGear(string slot) => Wardrobe != null ? OutfitGear(_wornSet, slot) : WornCosmetic(slot) ?? GearArt.Own(slot);

    /// <summary>The wings or halo she has on (null: none).</summary>
    public string? WornCosmetic(string slot) => Wardrobe != null ? OutfitCosmetic(_wornSet, slot)
        : Finds.Cosmetics.FirstOrDefault(c => c.Slot == slot && Collection.PerkOn(c.Id))?.Id;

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
            LoadSets(cfg);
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
        foreach (var own in GearArt.Slots.Select(GearArt.Own))              // (they can be picked for one outfit over the main one's)
            if (!Collection.HasPerk(own)) Collection.SetPerk(own, false);
        // wings and a halo worn before they belonged to outfits go into the main one
        foreach (var item in Finds.Cosmetics.Where(c => c.Slot != Finds.ClothesSlot && Collection.PerkOn(c.Id)).ToList())
        {
            Collection.SetPerk(item.Id, false);
            SetOutfitPiece(MainId(MainOutfit), item.Slot, item.Id);
        }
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
        var main = OutfitItems(MainId(MainOutfit));
        if (choice != Outfits.Auto)
        {
            var id = choice == Outfits.Own ? MainId(MainOutfit) : choice;
            _wantedSet = id;
            OutfitWhy = choice == Outfits.Own ? $"her main outfit ({MainOutfit + 1}): she does not dress for the day" : $"{Wardrobe.Find(choice)?.Name ?? choice}: put on by hand";
            return Clothes.Key(OutfitItems(id).Where(Clothes.Installed));
        }
        // before the weather has been asked this run, what it last put on her stays as it was
        var known = LastSky.Length > 0 || LastTempC != null;
        var run = known || _weatherAsked ? _outfitRun : new Outfits.WeatherRun { Id = _outfitRun.Id, Since = _outfitRun.Since };
        var before = (run.Id, run.Since);
        var want = Wardrobe.Pick(_outfitDate ?? Now(), LastSky, LastTempC, LastSeaC, OutfitSignedOn(), OutfitsNotNow(), BodySprite.HasOutfit, run, out var why, main, o => OutfitItems(o.Id));
        OutfitWhy = why;
        _wantedSet = Wardrobe.LastLead.Length > 0 ? Wardrobe.LastLead : MainId(MainOutfit);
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
        if (want == _body.Outfit && !CosmeticsDiffer()) { OutfitPending = null; _outfitPatience.Stop(); return; }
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

    void ChangeOutfit(string want, bool sparkle, bool quiet = false)
    {
        OutfitPending = null;
        _outfitPatience?.Stop();
        if (want == _body.Outfit) { _wornSet = _wantedSet; WearPerks(); return; }
        if (!_body.Wear(want, sparkle)) return;
        _wornSet = _wantedSet;
        WearPerks();
        Decide($"outfit: {(want == "" ? "her own clothes" : want)} ({OutfitWhy})");
        if (!_outfitStarted || quiet) return;              // dressed before she first appears: nothing to remark on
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
        // the lines of the outfit on her, whether picked by hand or called for; her own outfits have the lines about her own things
        var on = Wardrobe.Find(_body.Outfit) ?? Wardrobe.Find(OutfitChoice == Outfits.Auto ? Wardrobe.LastLead : OutfitChoice);
        var lines = on?.Say ?? Wardrobe.OwnSay;
        if (lines.Length == 0) return;
        LastOutfitLine = lines[_rng.RandiRange(0, lines.Length - 1)];
        SayAfter(LastOutfitLine, 12);
        Face(on == null ? "outfit_own" : "outfit");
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

    /// <summary>"auto", "own" or an outfit to put on. Saved, and she changes at once. False for an unknown outfit.</summary>
    public bool SetOutfitChoice(string choice)
    {
        if (Wardrobe == null) return false;
        if (choice is not (Outfits.Auto or Outfits.Own) && (Wardrobe.Find(choice) == null || !BodySprite.HasOutfit(choice))) return false;
        OutfitChoice = choice;
        OutfitsChanged();
        return true;
    }

    /// <summary>Makes one of her own outfits the main one (an outfit put on by hand comes off). False for no such outfit.</summary>
    public bool SetMainOutfit(int index)
    {
        if (Wardrobe == null || index < 0 || index >= MainSets) return false;
        MainOutfit = index;
        if (OutfitChoice is not (Outfits.Auto or Outfits.Own)) OutfitChoice = Outfits.Auto;
        OutfitsChanged();
        return true;
    }

    /// <summary>What an outfit is made of: one of her own ("main1"...) or one of the rules, as the user has it.</summary>
    public IReadOnlyList<string> OutfitItems(string id)
    {
        var items = _sets.TryGetValue(id, out var own) ? own : (IReadOnlyList<string>?)Wardrobe?.Find(id)?.Items ?? Array.Empty<string>();
        return items.Any(Locked) ? items.Where(i => !Locked(i)).ToArray() : items;
    }

    /// <summary>Has the user changed this outfit of the rules?</summary>
    public bool OutfitEdited(string id) => !IsMain(id) && _sets.ContainsKey(id);

    /// <summary>
    /// Changes one slot of an outfit: an item of that slot (it takes all of its slots), or <see cref="Outfits.Nothing"/>. Saved;
    /// if she has it on she changes at once. False for something that does not fit.
    /// </summary>
    public bool SetOutfitPiece(string id, string slot, string value)
    {
        if (Wardrobe == null || !IsMain(id) && Wardrobe.Find(id) == null) return false;
        if (Finds.Cosmetics.Any(c => c.Slot == slot))
        {
            if (value != Outfits.Nothing && (Finds.CosmeticById(value)?.Slot != slot || !Collection.HasPerk(value))) return false;
            var kept = OutfitItems(id).Where(i => Finds.CosmeticById(i)?.Slot != slot).ToList();
            if (value != Outfits.Nothing) kept.Add(value);
            StoreSet(id, kept);
            return true;
        }
        if (Clothes.Slots.All(s => s.Id != slot)) return false;
        // (her own things are what is left with nothing there; dyed, they are listed like the others)
        if (value == Outfits.Nothing && Clothes.Always.TryGetValue(slot, out var hers) && InItsColours(id, hers) is var dyed && dyed != hers) value = dyed;
        else if (value != Outfits.Nothing) value = InItsColours(id, value);
        var item = value == Outfits.Nothing ? null : Clothes.Find(value);
        if (value != Outfits.Nothing && (item == null || !Clothes.Installed(value) || !item.Slots.Contains(slot) || Locked(value))) return false;
        var slots = item?.Slots ?? new[] { slot };
        // an item that loses one of its slots goes altogether; her own things are not listed, they fill what is left empty
        var items = OutfitItems(id).Where(i => Clothes.Find(i) is { } worn ? !worn.Slots.Any(slots.Contains) : Finds.CosmeticById(i) != null).ToList();
        if (item != null && !Clothes.IsOwn(item.Id)) items.Add(item.Id);
        StoreSet(id, items);
        return true;
    }

    /// <summary>The colours each piece last had in each outfit, so one that is put back on is as the user dyed it.</summary>
    readonly Dictionary<(string Outfit, string Item), string> _dyes = new();

    /// <summary>A piece as it is dyed in an outfit: the way it is worn there, or was last. (One named with its colours keeps them.)</summary>
    public string InItsColours(string outfit, string item) =>
        Clothes.BaseId(item) != item ? item
        : OutfitItems(outfit).FirstOrDefault(i => Clothes.BaseId(i) == item) ?? _dyes.GetValueOrDefault((outfit, item), item);

    /// <summary>
    /// Dyes a piece an outfit has: <paramref name="part"/> 0 its main cloth, 1 its trim. In that outfit only; saved, and shown on
    /// her at once if she has it on. False for a piece that is not in it or cannot be dyed, or an unknown colour.
    /// </summary>
    public bool SetDye(string outfit, string item, int part, string swatch)
    {
        if (Wardrobe == null || !Dyes.Has(swatch)) return false;
        var items = OutfitItems(outfit).ToList();
        var at = items.FindIndex(i => Clothes.BaseId(i) == Clothes.BaseId(item));
        if (at < 0 && Clothes.IsOwn(item) && WearsOwn(items, item)) { at = items.Count; items.Add(item); }
        if (at < 0 || Clothes.Find(items[at]) is not { CanDye: true, Dye: { } now } || part < 0 || part >= now.Length) return false;
        var dye = now.ToArray();
        dye[part] = swatch;
        items[at] = Clothes.Dyed(items[at], dye);
        StoreSet(outfit, items, quiet: true);
        return true;
    }

    /// <summary>True if nothing in these items takes the place of this thing of her own.</summary>
    static bool WearsOwn(IEnumerable<string> items, string own) =>
        Clothes.Find(own) is { } mine && !items.Any(i => Clothes.BaseId(i) != own && Clothes.Find(i) is { } worn && worn.Slots.Any(mine.Slots.Contains));

    void RememberDyes(string outfit, IEnumerable<string> items)
    {
        foreach (var item in items.Where(i => Clothes.Find(i)?.Dye != null))
            if (Clothes.BaseId(item) is var plain && plain != item) _dyes[(outfit, plain)] = item;
            else _dyes.Remove((outfit, plain));
    }

    void StoreSet(string id, List<string> items, bool quiet = false)
    {
        RememberDyes(id, items);
        // her own things show again wherever a place comes free, as they were dyed; undyed they are not listed
        items = items.Where(i => !Clothes.IsOwn(i)).ToList();
        foreach (var own in Clothes.Always.Values)
            if (_dyes.TryGetValue((id, own), out var dyed) && !items.Contains(dyed) && WearsOwn(items, own)) items.Add(dyed);
        var made = Wardrobe!.Find(id)?.Items;
        if (made != null && made.Length == items.Count && made.All(items.Contains) || IsMain(id) && items.Count == 0) _sets.Remove(id);
        else _sets[id] = items;
        OutfitsChanged(quiet);
    }

    /// <summary>An outfit of the rules as it was made; one of her own emptied (her own clothes).</summary>
    public void ResetOutfit(string id)
    {
        if (Wardrobe == null || !_sets.Remove(id)) return;
        ForgetOwnDyes(id);
        OutfitsChanged();
    }

    /// <summary>The same for some of its pieces only (the wardrobe's clothes, or its gear); the others stay.</summary>
    public void ResetOutfit(string id, Func<string, bool> which)
    {
        if (!CanResetOutfit(id, which)) return;
        var items = AsReset(id, which);
        foreach (var own in Clothes.Always.Values.Where(which)) _dyes.Remove((id, own));
        StoreSet(id, items);
    }

    void ForgetOwnDyes(string id)
    {
        foreach (var own in Clothes.Always.Values) _dyes.Remove((id, own));
    }

    public bool CanResetOutfit(string id, Func<string, bool> which) =>
        Wardrobe != null && !AsReset(id, which).ToHashSet().SetEquals(OutfitItems(id));

    List<string> AsReset(string id, Func<string, bool> which) =>
        OutfitItems(id).Where(i => !which(i)).Concat((Wardrobe!.Find(id)?.Items ?? Array.Empty<string>()).Where(i => which(i) && !Locked(i))).ToList();

    /// <summary>What the user made of an outfit (null: it is as it was made), and putting that back.</summary>
    public IReadOnlyList<string>? OutfitRecord(string id) => _sets.GetValueOrDefault(id);
    public void RestoreOutfit(string id, IReadOnlyList<string>? record)
    {
        if (Wardrobe == null || !IsMain(id) && Wardrobe.Find(id) == null) return;
        var back = record ?? Wardrobe.Find(id)?.Items ?? Array.Empty<string>();
        foreach (var own in Clothes.Always.Values.Where(o => WearsOwn(back, o))) _dyes.Remove((id, own));      // (undyed, if it is not listed)
        RememberDyes(id, back);
        // (only colours changed: no sparkle, as when they were picked)
        var quiet = record != null && OutfitItems(id).Select(Clothes.BaseId).ToHashSet().SetEquals(record.Select(Clothes.BaseId));
        if (record == null) _sets.Remove(id); else _sets[id] = record.ToList();
        OutfitsChanged(quiet);
    }

    /// <param name="quiet">Only a colour is new: it is simply so, without a sparkle or a word from her.</param>
    void OutfitsChanged(bool quiet = false)
    {
        SaveOutfits();
        ChangeOutfit(WantedOutfit(), !quiet, quiet);
        OutfitChoiceChanged?.Invoke();
    }

    void LoadSets(ConfigFile cfg)
    {
        _sets.Clear();
        _dyes.Clear();
        OutfitChoice = cfg.GetValue(OutfitSection, "wear", Outfits.Auto).AsString();
        MainOutfit = Math.Clamp(cfg.GetValue(OutfitSection, "main", 0).AsInt32(), 0, MainSets - 1);
        foreach (var id in Enumerable.Range(0, MainSets).Select(MainId).Concat(Wardrobe!.All.Select(o => o.Id)))
        {
            // (a colour that is gone from the swatches: the piece as it was made)
            string Known(string i) => Clothes.Find(i) == null && Clothes.Find(Clothes.BaseId(i)) is { } plain ? plain.Id : i;
            if (cfg.HasSectionKey(OutfitSection, $"dyes_{id}")) RememberDyes(id, cfg.GetValue(OutfitSection, $"dyes_{id}").AsStringArray().Select(Known));
            if (cfg.HasSectionKey(OutfitSection, $"set_{id}"))
                _sets[id] = cfg.GetValue(OutfitSection, $"set_{id}").AsStringArray().Select(Known).Where(i => Clothes.Find(i) != null || Finds.CosmeticById(i) != null).ToList();
        }
        // saved before the belts and the smith's apron were things of their own: an outfit keeps the look it had
        if (!cfg.GetValue(OutfitSection, "waist", false).AsBool())
            foreach (var items in _sets.Values)
                foreach (var (from, added) in SplitOff)
                    if (items.Contains(from) && !items.Contains(added)) items.Add(added);
        // saved before she had outfits of her own: single picks by slot become the first one
        if (cfg.HasSectionKey(OutfitSection, "slots") && Wardrobe.Find(OutfitChoice) == null)
        {
            var picked = cfg.GetValue(OutfitSection, "slots").AsStringArray().Select(p => p.Split('='))
                .Where(p => p.Length == 2 && Clothes.Find(p[1]) != null).Select(p => p[1]).Distinct().ToList();
            if (picked.Count > 0) _sets[MainId(0)] = picked;
            if (OutfitChoice == "custom") OutfitChoice = Outfits.Own;
        }
        if (OutfitChoice is not (Outfits.Auto or Outfits.Own) && Wardrobe.Find(OutfitChoice) == null) OutfitChoice = Outfits.Auto;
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

    static readonly (string From, string Added)[] SplitOff =
    {
        ("ripped_shorts", "studded_belt"), ("ranger_trousers", "ranger_belt"), ("plate_faulds", "war_belt"),
        ("belted_shorts", "ragged_belts"), ("miner_dungarees", "miner_belt"), ("explorer_shorts", "explorer_belt"),
        ("smith_apron", "smith_trousers"), ("brawler_trousers", "brawler_sash"), ("angler_waders", "wading_belt"),
    };

    void SaveOutfits()
    {
        if (_outfitFile == null) return;
        var cfg = new ConfigFile();
        cfg.Load(_outfitFile);
        cfg.SetValue(OutfitSection, "wear", OutfitChoice);
        cfg.SetValue(OutfitSection, "main", MainOutfit);
        cfg.SetValue(OutfitSection, "waist", true);
        if (cfg.HasSectionKey(OutfitSection, "slots")) cfg.EraseSectionKey(OutfitSection, "slots");
        foreach (var id in Enumerable.Range(0, MainSets).Select(MainId).Concat(Wardrobe!.All.Select(o => o.Id)))
        {
            Keep($"set_{id}", _sets.GetValueOrDefault(id)?.ToArray());
            var dyes = _dyes.Where(d => d.Key.Outfit == id).Select(d => d.Value).OrderBy(d => d, StringComparer.Ordinal).ToArray();
            Keep($"dyes_{id}", dyes.Length > 0 ? dyes : null);
        }
        void Keep(string key, string[]? value)
        {
            if (value != null) cfg.SetValue(OutfitSection, key, value);
            else if (cfg.HasSectionKey(OutfitSection, key)) cfg.EraseSectionKey(OutfitSection, key);
        }
        cfg.SetValue(OutfitSection, "off", _outfitsOff.OrderBy(s => s, StringComparer.Ordinal).ToArray());
        cfg.SetValue(OutfitSection, "weather_id", _outfitRun.Id);
        cfg.SetValue(OutfitSection, "weather_since", _outfitRun.Since.ToString("s", System.Globalization.CultureInfo.InvariantCulture));
        cfg.Save(_outfitFile);
    }

    // ---- debug ----

    /// <summary>For the self-test: writes her outfits to a file of its own, reads them back, and tells what came back.</summary>
    public IReadOnlyDictionary<string, List<string>> SavedOutfits(string file)
    {
        var mine = _outfitFile;
        _outfitFile = file;
        SaveOutfits();
        var cfg = new ConfigFile();
        cfg.Load(file);
        LoadSets(cfg);
        _outfitFile = mine;
        return _sets;
    }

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
            : o.Lunar is { } moon ? LunarYear.NewYear(year)?.AddDays(moon.First)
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
        if (line != null) Say(new[] { line }, "your town", $"{temp:0}", turn: Turn.Now);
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
