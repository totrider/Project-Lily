using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The pranks of a joke day (April Fools; the words and numbers are jokes.json days[].pranks): a legendary find that is an old boot,
/// a crystal she is not in, and a shop that stands on its head. Each happens at most once or twice that day, remembered through a
/// restart, and only while the user is there to see it.
/// </summary>
public partial class Brain
{
    string? _prankFile;
    readonly Dictionary<string, (string Day, int Times)> _pranks = new();
    double _fakeFindAt = double.NegativeInfinity;
    bool _shopTurned;

    /// <summary>The line of the last prank, and the junk and the real find of the last fake find.</summary>
    public string LastPrankLine { get; private set; } = "";
    public (Finds.Find Junk, Finds.Find Real)? LastFakeFind { get; private set; }

    /// <summary>Remembers in this file which pranks she has played today.</summary>
    public void StartPranks(string? path)
    {
        _prankFile = path;
        _body.OddWalkOnWander = OddWalkNow;
        TreeExiting += () => { if (_body.OddWalkOnWander == OddWalkNow) _body.OddWalkOnWander = null; };
        _pranks.Clear();
        var file = new ConfigFile();
        if (path == null || file.Load(path) != Error.Ok) return;
        foreach (var id in file.GetSections()) _pranks[id] = (file.GetValue(id, "day", "").AsString(), file.GetValue(id, "times", 0).AsInt32());
    }

    string PrankDay => Now().ToString("yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture);

    /// <summary>How often she has played this one today.</summary>
    public int PrankTimes(string id) => _pranks.TryGetValue(id, out var p) && p.Day == PrankDay ? p.Times : 0;

    void PrankPlayed(string id)
    {
        _pranks[id] = (PrankDay, PrankTimes(id) + 1);
        if (_prankFile == null) return;
        var file = new ConfigFile();
        foreach (var (name, p) in _pranks)
        {
            file.SetValue(name, "day", p.Day);
            file.SetValue(name, "times", p.Times);
        }
        file.Save(_prankFile);
    }

    string PrankLine(string[] lines) => lines.Length == 0 ? "" : lines[_rng.RandiRange(0, lines.Length - 1)];

    // ---- the legendary boot ----

    bool FakeFindDue() => JokeDay?.Pranks.Find is { } p && PrankTimes("find") < p.Times && Clock - _fakeFindAt >= p.GapMinutes * 60
        && (IdleFor?.Invoke() ?? 0) < p.PresentSeconds && _rng.Randf() < p.Chance;

    /// <summary>
    /// A piece of junk comes up with everything a legendary find gets, and she holds it up as proudly. Then she owns up and takes out
    /// what the dig really brought, which is hers as always.
    /// </summary>
    bool BeginFakeFind(Func<BodyController.DigPlan, bool> start)
    {
        if ((JokeDay ?? Jokes.Days.FirstOrDefault(d => d.Pranks.Find != null))?.Pranks.Find is not { } prank) return false;
        var props = prank.Props.Select(Finds.ById).Where(f => f != null && BodySprite.FindPicture(f.Id) != null).ToList();
        var real = Finds.Toward(Finds.Pick(_rng.Randf, _digFavours, LastFind?.Id, luck: DigLuck), Collection, _rng.Randf);
        if (props.Count == 0 || real is not { Junk: false } || BodySprite.FindPicture(real.Id) is not { } picture) return false;      // (junk after junk is no joke)
        var junk = props[_rng.RandiRange(0, props.Count - 1)]!;
        var top = Finds.Rarities[^1];
        var line = PrankLine(prank.Say).Replace("{name}", junk.Name);
        var reveal = PrankLine(prank.Reveal);
        var said = Finds.Line(real, Collection.Count(real.Id) + 1, _rng.Randf);
        var hold = SpeechBubble.ReadTime(said) + Finds.RarityOf(real).Hold;
        var (up, seen) = (false, false);
        var item = new BodyController.DigItem(picture, hold + 0.2, () =>
        {
            seen = true;
            LastFind = real;
            LastFindLine = said;
            LastVerdict = true;
            GainXp(Finds.XpOf(real, Collection.Count(real.Id) == 0, DigLevel));
            EarnFind(real);
            Claim(real);
            if (said.Length > 0) _bubble.Say(said, hold, _body.FindLift);
            Face($"dig_{Finds.RarityOf(real).Id}");
            Changed?.Invoke();
        }, Finds.RarityOf(real).Colour, Finds.Excitement(real));
        return start(new BodyController.DigPlan(_rng.RandiRange(Finds.Swings.Min, Finds.Swings.Max) + top.Swings, BodySprite.FindPicture(junk.Id), true,
            SpeechBubble.ReadTime(line) + top.Hold,
            Shown: () =>
            {
                PrankPlayed("find");
                _fakeFindAt = Clock;
                LastFakeFind = (junk, real);
                LastFind = null;
                LastFindLine = LastPrankLine = line;
                LastPondered = false;
                LastVerdict = null;
                _bubble.Say(line, SpeechBubble.ReadTime(line) + top.Hold, _body.FindLift);
                Face($"dig_{top.Id}");
                Changed?.Invoke();
            },
            Unearthed: () => { up = true; Unearth(new[] { real }); },
            Ended: done =>
            {
                if (!done && up && !seen) DigCut(new[] { real });
                if (done && !AskWish()) AnnounceLevel();
            },
            Excitement: top.Excitement,
            Glow: top.Colour,
            Loot: new[] { item },
            Opening: () =>
            {
                LastPrankLine = reveal;
                _bubble.Say(reveal, SpeechBubble.ReadTime(reveal), _body.FindLift);
                Face("joke_punch");
            },
            OpeningSeconds: Math.Max(0, SpeechBubble.ReadTime(reveal) - 1)));          // (the rattle and the burst take the last second)
    }

    /// <summary>Debug: the fake legendary find now, whatever the date.</summary>
    public string DebugFakeFind()
    {
        if (_body.Asleep || _busy) return "she is busy";
        var said = "she has no junk to show off with";
        // junk may come up as the real find, which is no prank: a few tries
        for (var i = 0; i < 20; i++)
            if (BeginFakeFind(plan => { said = _body.DebugDig(plan); return true; })) break;
        return said;
    }

    // ---- backwards day and the silly walk ----

    double _oddWalkAt = double.NegativeInfinity;                // the last of either: they never come close together

    static Jokes.WalkPrank? WalkPrankOf(Jokes.Pranks? pranks, bool silly) => silly ? pranks?.Silly : pranks?.Backwards;

    /// <summary>A pause on the ground: does she start walking oddly now?</summary>
    bool OddWalkNow()
    {
        if (JokeDay == null || _bubble.Showing || _sensor.IsFullscreen(_sensor.GetForeground())) return false;
        var silly = _rng.Randf() < 0.5f;
        return OddWalkNow(silly) || OddWalkNow(!silly);
    }

    bool OddWalkNow(bool silly)
    {
        var id = silly ? "silly" : "backwards";
        if (WalkPrankOf(JokeDay?.Pranks, silly) is not { } p || PrankTimes(id) >= p.Times || Clock - _oddWalkAt < p.GapMinutes * 60
            || (IdleFor?.Invoke() ?? 0) >= p.PresentSeconds || _rng.Randf() >= p.Chance) return false;
        PrankPlayed(id);
        return BeginOddWalk(silly);
    }

    bool BeginOddWalk(bool silly)
    {
        if ((WalkPrankOf(JokeDay?.Pranks, silly) ?? Jokes.Days.Select(d => WalkPrankOf(d.Pranks, silly)).FirstOrDefault(w => w != null)) is not { } p) return false;
        _oddWalkAt = Clock;
        _body.WalkOddly(p.Strolls, silly, moment =>
        {
            var lines = moment switch { "start" => p.Start, "middle" => p.Middle, _ => p.End };
            SayWithFace(LastPrankLine = PrankLine(lines), moment == "end" ? "joke_punch" : "humming");
        });
        return true;
    }

    /// <summary>Debug: she walks backwards for a minute, whatever the date.</summary>
    public string DebugBackwards() => DebugOddWalk(false);

    /// <summary>Debug: her silly walk for a minute, whatever the date.</summary>
    public string DebugSillyWalk() => DebugOddWalk(true);

    string DebugOddWalk(bool silly)
    {
        if (_body.Asleep || _busy || !_body.IdleOnGround) return "she is busy, or not on the ground";
        if (!_body.WanderEnabled) return "she is told to stay put: let her roam first";
        if (!BeginOddWalk(silly)) return "no words for it";
        _body.DebugWander();
        return silly ? "she walks her silly walk for a minute" : "she walks backwards for a minute";
    }

    // ---- the empty crystal ----

    /// <summary>Should the crystal she arrives in be empty this time?</summary>
    public bool CrystalPrankDue => JokeDay?.Pranks.Crystal != null && PrankTimes("crystal") == 0 && !_sensor.IsFullscreen(_sensor.GetForeground());

    /// <summary>The user has clicked it: that was the one for today.</summary>
    public void CrystalPrankSprung() => PrankPlayed("crystal");

    /// <summary>She has walked in from the side.</summary>
    public void CrystalPrankOver()
    {
        if ((JokeDay ?? Jokes.Days.FirstOrDefault(d => d.Pranks.Crystal != null))?.Pranks.Crystal is not { } prank || _body.Asleep) return;
        SayWithFace(LastPrankLine = PrankLine(prank.Say), "joke_punch");
    }

    // ---- the shop on its head ----

    /// <summary>Its sign stands on its head today.</summary>
    public bool ShopUpsideDown => JokeDay?.Pranks.Shop != null;

    /// <summary>The first look at a visit's stall on such a day: true once, and the stall opens on its head.</summary>
    public bool TurnShopOver()
    {
        if (!ShopUpsideDown || _shopTurned) return false;
        return _shopTurned = true;
    }

    string[]? PrankShopLines(string moment) => JokeDay?.Pranks.Shop?.Say.GetValueOrDefault(moment) is { Length: > 0 } lines && (moment != "bought") ? lines : null;

    /// <summary>The day's joke among its wares, unless she has one.</summary>
    void PrankShopStock()
    {
        if (JokeDay?.Pranks.Shop is { } p && Finds.ById(p.Thing) != null && Collection.Count(p.Thing) == 0) Shop.Slip(p.Thing, p.Price);
    }

    /// <summary>She has bought it, and puts it on at once.</summary>
    void JokeBought()
    {
        if (_shopSign == null || Jokes.Days.Select(d => d.Pranks.Shop).FirstOrDefault(p => p != null) is not { } prank) return;
        SayWithFace(LastShopLine = LastPrankLine = PrankLine(prank.Say["bought"]), "dig_keep");
        _body.LevelUp(Finds.Rarities[^1].Colour, 2, 1);
    }
}
