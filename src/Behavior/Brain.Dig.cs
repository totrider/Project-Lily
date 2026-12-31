using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// Digging (<see cref="Finds"/>): when her roaming dice say "dig", this picks what comes up (a rarity, a category, a find) and
/// what she says about it; the moves are the body's (BodyController.Dig.cs). The rarer the find, the more excited she is: more
/// swings, a longer look, a cry in front of her line, a face of its own (faces.json: dig_&lt;rarity&gt;, dig_junk) and cheers.
/// What she keeps goes into her collection; junk is thrown away. It needs no contract:
/// it shows nothing of the user's screen. Only the extra eagerness while a game is in front looks at the window, and only
/// under Clause 4.
/// </summary>
public partial class Brain
{
    /// <summary>What she can dig up (set before she enters the tree).</summary>
    public Finds Finds { get; set; } = Finds.Load();
    /// <summary>What she has dug up and kept (set before she enters the tree; the self-test gives her a throwaway one).</summary>
    public Collection Collection { get; set; } = new();
    /// <summary>The last thing she dug up and held up, and what she said about it.</summary>
    public Finds.Find? LastFind { get; private set; }
    public string LastFindLine { get; private set; } = "";
    /// <summary>Whether she kept the last find (null until she has made up her mind), whether she had to think about it, and what she said.</summary>
    public bool? LastVerdict { get; private set; }
    public bool LastPondered { get; private set; }
    public string LastVerdictLine { get; private set; } = "";
    /// <summary>The last loot box she dug up: its kind, its rarity (index) and what was in it.</summary>
    public (Finds.Box Box, int Rarity, IReadOnlyList<Finds.Find> Loot)? LastBox { get; private set; }

    IReadOnlyCollection<string>? _digFavours;
    double _digLuck = 1;

    void InitDig()
    {
        _body.DigOnWander = () => BeginDig(null, null, null, _body.Dig);
        if (!Collection.HasXp) Collection.SeedXp(id => Finds.ById(id) is { } f ? Finds.XpOf(f) : 0);      // a collection from before levels
        _saidLevel = DigLevel;
        GrantCapes();                   // (one she earned before there were capes)
        WearPerks();
    }

    /// <summary>Her training weapons (finds.json 'starter') are hers from the start: any she is without is put in her collection.
    /// The app calls this once she is set up.</summary>
    public void GrantStarters()
    {
        foreach (var find in Finds.All.Where(f => f.Starter && Collection.Count(f.Id) == 0)) Collection.Add(find.Id);
    }

    // ---- the wish ----

    /// <summary>The last wish she made, as she asked it and as it ended.</summary>
    public string LastWishLine { get; private set; } = "";

    /// <summary>Shows the dragon and the choice of wishes (set by the app; false or null = nobody to ask, so no wish now).</summary>
    public Func<bool>? OpenWish { get; set; }

    /// <summary>With the whole set in her collection the dragon comes. Nothing is used up until a wish is chosen.</summary>
    public bool AskWish()
    {
        if (OpenWish == null || !Finds.CanWish(Collection) || Finds.OpenWishes(Collection).Count == 0) return false;
        if (!_body.LevelUp(Finds.LevelColour, 4, 4) || !OpenWish()) return false;
        if (Finds.WishAsk.Length > 0) _bubble.Say(Finds.WishAsk[_rng.RandiRange(0, Finds.WishAsk.Length - 1)], 6);
        Face("dig_legendary");
        return true;
    }

    /// <summary>The wish is chosen: one of each orb leaves her (to be found anew) and it comes true. Returns the things that
    /// arrived (none for levels or the halo), or null when there is no such wish to make.</summary>
    public IReadOnlyList<Finds.Find>? MakeWish(string id)
    {
        if (!Finds.CanWish(Collection) || Finds.OpenWishes(Collection).FirstOrDefault(w => w.Id == id) is not { } wish) return null;
        foreach (var orb in Finds.WishSet) Collection.Take(orb, 1);
        var got = new List<Finds.Find>();
        if (wish.Hoard > 0) got.AddRange(Finds.Hoard(Collection, wish.Hoard, _rng.Randf));
        if (wish.Weapon) { var legends = Finds.UnmadeLegends(Collection); got.Add(legends[_rng.RandiRange(0, legends.Count - 1)]); }
        foreach (var find in got) Collection.Add(find.Id);
        if (wish.Perk.Length > 0) SetCosmetic(wish.Perk, true);
        if (wish.Levels > 0) Collection.SetXp(Math.Max(Collection.Xp, Finds.XpFor(Math.Min(Finds.MaxLevel, DigLevel + wish.Levels))));
        string One(string[] lines) => lines.Length == 0 ? "" : lines[_rng.RandiRange(0, lines.Length - 1)];
        var line = $"{One(wish.Say)} {One(wish.After)}".Trim().Replace("{name}", got.Count == 1 ? got[0].Name : "it");
        LastWishLine = line;
        if (line.Length > 0) _bubble.Say(line);
        _body.LevelUp(Finds.LevelColour, 4, 4);
        Face("dig_legendary");
        _saidLevel = DigLevel;
        Changed?.Invoke();
        return got;
    }

    /// <summary>Puts on what a wish gave her (and takes off what she has put away).</summary>
    public void WearPerks()
    {
        _body.WearHalo(WornCosmetic("halo") != null);
        _body.WearWings(WornCosmetic("wings"));
        _body.WearGear(WornGear(GearArt.BowSlot), WornGear(GearArt.StringSlot));
        _body.WearPick(WornGear(GearArt.ShaftSlot), WornGear(GearArt.CoreSlot), WornGear(GearArt.LeftSlot), WornGear(GearArt.RightSlot));
        _body.WearClaw(WornGear(GearArt.HandleSlot), WornGear(GearArt.BarrelSlot), WornGear(GearArt.HookSlot), WornGear(GearArt.CordSlot));
        _body.WearRod(WornGear(GearArt.RodSlot), WornGear(GearArt.LineSlot), WornGear(GearArt.BobberSlot));
    }


    /// <summary>Debug: gives her whatever of the set is missing and calls the dragon.</summary>
    public string DebugWish()
    {
        foreach (var find in Finds.WishMissing(Collection)) Collection.Add(find.Id);
        return AskWish() ? "the dragon is here" : "she has the whole set now, but the dragon does not come: she is busy (press again when she is free)";
    }

    // ---- her digging level ----

    int _saidLevel = 1;                 // the level she last announced

    /// <summary>Her digging level: every dig gives experience by the rarity of what comes up (finds.json 'levels').</summary>
    public int DigLevel => Finds.LevelFor(Collection.Xp);
    /// <summary>What she said about her last new level, and which level that was.</summary>
    public string LastLevelLine { get; private set; } = "";
    public int LastLevelSaid { get; private set; }

    /// <summary>{dig_level} in a line = her digging level (every line she says passes here, see AppMain).</summary>
    public string FillLevel(string line) => line.Contains("{dig_level}") ? line.Replace("{dig_level}", DigLevel.ToString()) : line;

    /// <summary>A dig is over: if she has reached a new level since she last said so, she celebrates it.</summary>
    void AnnounceLevel()
    {
        var cape = GrantCapes();
        var level = DigLevel;
        if (level <= _saidLevel) { _saidLevel = level; return; }
        var from = _saidLevel;
        _saidLevel = level;
        EarnLevels(from, level);
        var big = Finds.PassedMilestone(from, level) || level >= Finds.MaxLevel;
        if (!_body.LevelUp(Finds.LevelColour, big ? 4 : 3, big ? 4 : 2)) return;
        var line = cape.Length > 0 ? cape : FillLevel(Finds.LevelLine(from, level, _rng.Randf));
        LastLevelLine = line;
        LastLevelSaid = level;
        SayAfter(line, 15);
        Face("dig_level");
        Changed?.Invoke();
    }

    /// <summary>Her level in a line, for the debug window.</summary>
    public string LevelSummary()
    {
        var level = DigLevel;
        var next = level < Finds.MaxLevel ? $", {Finds.XpFor(level + 1) - Collection.Xp:0} to level {level + 1}" : ", the highest";
        var last = LastXpGain > 0 ? $"; the last thing she dug up gave {LastXpGain:0.#}" : "";
        return $"digging level {level} ({Collection.Xp:0} experience{next}{last})";
    }

    /// <summary>The experience the last thing she dug up gave.</summary>
    public double LastXpGain { get; private set; }

    void GainXp(double amount)
    {
        LastXpGain = amount;
        Collection.AddXp(amount);
    }

    /// <summary>Debug: more experience (0 = just enough for the next level), and she celebrates if it makes a new level.</summary>
    public string DebugAddXp(double amount = 0)
    {
        var level = DigLevel;
        if (amount <= 0) amount = level < Finds.MaxLevel ? Finds.XpFor(level + 1) - Collection.Xp + 0.01 : 0;
        Collection.AddXp(amount);
        AnnounceLevel();
        return LevelSummary() + (LastLevelSaid == DigLevel && DigLevel > level ? $": {LastLevelLine}" : DigLevel > level ? " (she is busy: no celebration)" : "");
    }

    /// <summary>Debug: sets her level outright (1 = back to the start), without a celebration.</summary>
    public string DebugSetLevel(int level)
    {
        Collection.SetXp(level <= 1 ? 0 : Finds.XpFor(level));
        _saidLevel = DigLevel;
        return LevelSummary();
    }

    void ExitDig() => _body.DigOnWander = null;

    /// <summary>
    /// A window came to the front: while it is a game (Clause 4) she digs more often, and a game about digging more often still,
    /// with its own things likelier to come up and better luck with the rarities.
    /// </summary>
    void RefreshDigMood(WindowId id)
    {
        _digFavours = null;
        _digLuck = 1;
        FrontGame = null;
        var boost = 1.0;
        if (Active is { } c && c.Allows("games") && !id.IsNone)
        {
            var info = _sensor.GetInfo(id);
            // a hand-written entry (finds.json 'games') first, then what she works out from the game's tags (game_tags.json)
            if (Finds.GameFor(info.Title, info.Program) is { } game) { boost = game.Boost; _digFavours = game.Favours; _digLuck = game.Luck; }
            else if (Games?.Resolve(info, Finds) is { } profile) { FrontGame = profile; boost = profile.Boost; _digFavours = profile.Favours; _digLuck = profile.Luck; }
            else if (_remarks.IsGame(info.Program)) boost = Finds.GameBoost;
        }
        _body.DigBoost = boost;
    }

    GameProfiles? _games;

    /// <summary>
    /// What kind of game is in front, from its tags (null = she does not use them). A game's Steam tags are looked up once, in the
    /// background, if the user allows it; when that is done the game in front is looked at again.
    /// </summary>
    public GameProfiles? Games
    {
        get => _games;
        set
        {
            if (_games != null) _games.Learned -= OnGameLearned;
            _games = value;
            if (_games != null) _games.Learned += OnGameLearned;
        }
    }

    /// <summary>What she worked out about the game in front by its tags (null: none, or a game of finds.json's own list).</summary>
    public GameProfile? FrontGame { get; private set; }

    void OnGameLearned(string key)
    {
        var front = _sensor.GetForeground();
        if (!front.IsNone) RefreshDigMood(front);
    }

    /// <summary>
    /// Picks a find (or takes <paramref name="forced"/>; <paramref name="category"/> and <paramref name="rarity"/> narrow the
    /// pick), works out her line and how excited she is, and hands the dig to <paramref name="start"/>.
    /// </summary>
    bool BeginDig(Finds.Find? forced, string? category, int? rarity, Func<BodyController.DigPlan, bool> start, bool? verdict = null)
    {
        if (_body.Asleep || _busy) return false;
        var own = forced == null && category == null && rarity == null;
        if (own && _bubble.Showing) return false;           // not in the middle of saying something
        if (own && FakeFindDue() && BeginFakeFind(start)) return true;      // (April Fools: Brain.Pranks.cs)
        if (own && _rng.Randf() < Finds.BoxChance * DigLuck && Finds.PickBox(_rng.Randf) is { } box)
            return BeginBox(box, Finds.RollRarity(_rng.Randf, DigLuck), start, own: true);
        var find = forced ?? Finds.Pick(_rng.Randf, _digFavours, LastFind?.Id, category, rarity, own ? DigLuck : 1);
        if (own) find = Finds.Toward(find, Collection, _rng.Randf);
        if (find == null) return false;
        // a piece of the wish set she already has turns into one she is still looking for
        if (forced == null && Finds.WishSet.Contains(find.Id) && Collection.Count(find.Id) > 0 && Finds.WishMissing(Collection) is { Count: > 0 } missing)
            find = missing[_rng.RandiRange(0, missing.Count - 1)];
        var tier = Finds.RarityOf(find);
        var thrill = !find.Junk;                            // junk is junk, however rare
        // her own judgement: does she keep it? When that is open (or forced), she looks it over first and then says so
        var owned = Collection.Count(find.Id);
        var chance = Finds.WantedForForge(find, Collection) ? 1 : Finds.KeepChance(find, owned, Mischief);     // something she wants to make needs it
        var keep = verdict ?? _rng.Randf() < chance;
        var ponder = verdict != null || (chance > 0 && chance < 1);
        var ponderLine = ponder ? Finds.PonderLine(_rng.Randf) : "";
        var verdictLine = ponder ? Finds.VerdictLine(find, keep, owned, _rng.Randf) : "";
        var verdictSeconds = SpeechBubble.ReadTime(verdictLine);
        var line = (own && !find.Quiet ? FindReference(find) : null) ?? Finds.Line(find, owned + 1, _rng.Randf);      // her own digs only: a debug dig shows the find's own line
        var seconds = SpeechBubble.ReadTime(line) + (thrill ? tier.Hold : 0);
        var swings = _rng.RandiRange(Finds.Swings.Min, Finds.Swings.Max) + (thrill ? tier.Swings : 0);
        var (up, shown) = (false, false);
        return start(new BodyController.DigPlan(swings, BodySprite.FindPicture(find.Id), keep, seconds + 0.3,
            Unearthed: () => { up = true; Unearth(keep ? new[] { find } : Array.Empty<Finds.Find>()); },
            Lock: thrill && find.Rarity >= 2 ? BodyController.DigLock.LastSwing : BodyController.DigLock.None,       // from rare on she is not to be interrupted
            Shown: () =>
            {
                shown = true;
                if (own) Spend("dig");                      // (her luck was drawn when she began; a dig cut short costs none of it)
                LastFind = find;
                LastFindLine = line;
                LastPondered = ponder;
                LastVerdict = ponder ? null : keep;
                LastVerdictLine = "";
                GainXp(Finds.XpOf(find, keep && owned == 0, DigLevel));       // digging it up is what counts, kept or not; a new kind for the hoard counts more
                EarnFind(find);
                if (keep && !ponder) Claim(find);
                if (line.Length > 0) _bubble.Say(line, seconds, _body.FindLift);          // above what she holds up
                Face(find.Junk ? "dig_junk" : find.Quiet ? "dig_quiet" : $"dig_{tier.Id}");
                Changed?.Invoke();
            },
            Ended: done =>
            {
                if (!done && up)
                {
                    if (!shown && own) Spend("dig");
                    DigCut(shown ? Array.Empty<Finds.Find>() : new[] { find });
                }
                if (done && own) BuriedAcorn();
                if (done && !AskWish()) AnnounceLevel();
            },
            Excitement: Finds.Excitement(find),
            Glow: tier.Colour,
            Dust: find.Junk,
            Quiet: find.Quiet,
            PonderSeconds: ponder ? Math.Max(Finds.PonderSeconds, SpeechBubble.ReadTime(ponderLine)) : 0,
            Pondering: () =>
            {
                if (ponderLine.Length > 0) _bubble.Say(ponderLine, Finds.PonderSeconds, _body.FindLift);
                Face("dig_ponder");
            },
            VerdictSeconds: ponder ? verdictSeconds + 0.2 : 0,
            Judged: () =>
            {
                LastVerdict = keep;
                LastVerdictLine = verdictLine;
                if (keep) Claim(find);
                if (verdictLine.Length > 0) _bubble.Say(verdictLine, verdictSeconds, _body.FindLift);
                Face(keep ? "dig_keep" : "dig_toss");
                Changed?.Invoke();
            }));
    }

    /// <summary>
    /// A loot box comes up: she shows it, opens it, and takes out what is in it, one thing after the other, each with its own
    /// line, light and face; all of it goes into her collection.
    /// </summary>
    bool BeginBox(Finds.Box box, int rarity, Func<BodyController.DigPlan, bool> start, bool own = false, FishingData.Chest? sea = null)
    {
        rarity = Math.Clamp(rarity, 0, Finds.Rarities.Count - 1);
        var tier = Finds.Rarities[rarity];
        var look = sea == null ? $"{box.Id}_{tier.Id}" : sea.Picture;
        var closed = BodySprite.FindPicture(look);
        if (closed == null) return false;
        var loot = Finds.Loot(box, rarity, _rng.Randf);
        for (var i = 0; i < loot.Count; i++) loot[i] = Finds.Toward(loot[i], Collection, _rng.Randf, box.Categories, loot.Take(i).ToList())!;
        loot = loot.Where(f => BodySprite.FindPicture(f.Id) != null).ToList();
        if (loot.Count == 0) return false;
        var line = sea == null ? Finds.BoxLine(box, rarity, _rng.Randf) : FishLine(sea.Say);
        var seconds = SpeechBubble.ReadTime(line);
        var had = new Dictionary<string, int>();
        var items = new List<BodyController.DigItem>();
        var (up, shown, out_) = (false, false, 0);
        BodyController.DigItem Item(Finds.Find f)
        {
            had[f.Id] = had.GetValueOrDefault(f.Id) + 1;
            var said = Finds.Line(f, Collection.Count(f.Id) + had[f.Id], _rng.Randf);
            var hold = SpeechBubble.ReadTime(said);
            return new BodyController.DigItem(BodySprite.FindPicture(f.Id)!, hold + 0.2, () =>
            {
                LastFind = f;
                LastFindLine = said;
                LastVerdict = true;
                if (sea == null) GainXp(Finds.XpOf(f, Collection.Count(f.Id) == 0, DigLevel));      // (a chest from the pond is no digging)
                EarnFind(f);
                Claim(f);
                out_++;
                if (said.Length > 0) _bubble.Say(said, hold, _body.FindLift);
                Face(f.Junk ? "dig_junk" : $"dig_{Finds.RarityOf(f).Id}");
                Changed?.Invoke();
            }, Finds.RarityOf(f).Colour, Finds.Excitement(f));
        }
        foreach (var find in loot) items.Add(Item(find));
        var gone = false;                                      // it blew up: what was in it lies about
        return start(new BodyController.DigPlan(_rng.RandiRange(Finds.Swings.Min, Finds.Swings.Max) + tier.Swings, closed, true, seconds + 0.3,
            Unearthed: () => { up = true; Unearth(loot); },
            Lock: BodyController.DigLock.Shown,
            Shown: () =>
            {
                shown = true;
                if (own) Spend("dig");
                LastBox = (box, rarity, loot);
                LastFind = null;
                LastFindLine = line;
                LastPondered = false;
                LastVerdict = null;
                if (line.Length > 0) _bubble.Say(line, seconds, _body.FindLift);
                Face($"dig_{tier.Id}");
                Changed?.Invoke();
            },
            Ended: done =>
            {
                if (!done && up)
                {
                    if (!shown && own) Spend("dig");
                    DigCut(loot.Skip(out_), xp: sea == null);
                }
                if (done && !gone && !AskWish()) AnnounceLevel();
            },
            Excitement: Math.Max(1, tier.Excitement),
            Glow: tier.Colour,
            Loot: items,
            Opened: BodySprite.FindPicture(look + "_open"),
            Opening: () =>
            {
                var opening = Finds.BoxOpeningLine(box, _rng.Randf);
                if (opening.Length > 0) _bubble.Say(opening, 1.1, _body.FindLift);
                Face("dig_ponder");
            },
            Emptied: () =>
            {
                var done = Finds.BoxDoneLine(box, _rng.Randf);
                if (done.Length > 0) _bubble.Say(done);
                Face("dig_keep");
            },
            Curse: sea is { Curse.Length: > 0 } ? CurseOf(sea, loot, Item, () => gone = true) : null));
    }

    /// <summary>Debug: she digs up a loot box now. <paramref name="kind"/>: a box's id; <paramref name="rarity"/>: a rarity's id, or "" for her own dice.</summary>
    public string DebugDigBox(string kind, string rarity = "")
    {
        if (Finds.BoxById(kind) is not { } box) return $"no box called {kind}";
        var tier = rarity.Length == 0 ? Finds.RollRarity(_rng.Randf) : Finds.Rarities.ToList().FindIndex(r => r.Id == rarity);
        if (tier < 0) return $"no rarity called {rarity}";
        if (_body.Asleep || _busy) return "she is busy";
        var said = "she has no picture for that box, or nothing to put in it";
        BeginBox(box, tier, plan => { said = _body.DebugDig(plan); return true; });
        return said;
    }

    /// <summary>
    /// Debug: she digs now. <paramref name="what"/>: a find's id, a category's id, a rarity's id, or "" for her own dice.
    /// <paramref name="keep"/> settles her verdict (she still looks it over first); null = her own judgement.
    /// </summary>
    public string DebugDig(string what = "", bool? keep = null)
    {
        Finds.Find? forced = null;
        string? category = null;
        int? rarity = null;
        if (what.Length > 0)
        {
            var tier = Finds.Rarities.ToList().FindIndex(r => r.Id == what);
            if (Finds.Categories.Any(c => c.Id == what && !c.Made)) category = what;
            else if (tier >= 0) rarity = tier;
            else if ((forced = Finds.ById(what)) == null) return $"no find, category or rarity called {what}";
        }
        var said = category != null ? $"she has nothing to dig up in '{what}' yet" : "she has nothing to dig up (finds.json is empty)";
        BeginDig(forced, category, rarity, plan => { said = _body.DebugDig(plan); return true; }, keep);
        return said;
    }

    /// <summary>Her collection in a line, for the debug window: how many things, and how many of each rarity.</summary>
    public string CollectionSummary()
    {
        if (Collection.Total == 0) return $"her collection is empty; {LevelSummary()}";
        var tiers = Finds.Rarities.Select((r, i) => (r.Id, Count: Finds.All.Where(f => f.Rarity == i).Sum(f => Collection.Count(f.Id))))
            .Where(t => t.Count > 0).Select(t => $"{t.Count} {t.Id}");
        // then the inventory itself: a line per category, each thing with how many she has
        var lines = Finds.Categories.Select(c => (c.Name, Things: Finds.All.Where(f => f.Category == c.Id && Collection.Count(f.Id) > 0)
                .OrderByDescending(f => f.Rarity).Select(f => Collection.Count(f.Id) > 1 ? $"{f.Name} x{Collection.Count(f.Id)}" : f.Name).ToList()))
            .Where(c => c.Things.Count > 0).Select(c => $"{c.Name} ({c.Things.Count}): {string.Join(", ", c.Things)}");
        return $"her collection: {Collection.Total} things of {Collection.Kinds} kinds ({string.Join(", ", tiers)}); {LevelSummary()}\n{string.Join("\n", lines)}\n{ForgeSummary()}";
    }
}
