using System;
using System.Collections.Generic;
using System.Linq;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Props: now and then she takes one of the things she dug up and kept out of her pouch, holds it up and says something about it,
/// then puts it back, or (on the ground, with <see cref="ThrowChance"/>) throws it and goes to fetch it. This picks the thing (from her <see cref="Collection"/>) and the line (finds.json "admire"); the moves are the
/// body's (BodyController.Props.cs). Like digging it needs no contract: it shows nothing of the user's screen.
/// </summary>
public partial class Brain
{
    /// <summary>The last thing she took out to look at, and what she said about it.</summary>
    public Finds.Find? LastProp { get; private set; }
    public string LastPropLine { get; private set; } = "";
    /// <summary>Chance that, on the ground, she throws the thing after looking at it (and fetches it again).</summary>
    public double ThrowChance { get; set; } = 0.35;
    /// <summary>The last number she rolled with one of her dice (0 = none yet), and which die it was.</summary>
    public int LastRoll { get; private set; }
    public Finds.Find? LastDie { get; private set; }
    /// <summary>How many dice have come to rest this run, and whether she has a thing out right now.</summary>
    public int Rolls { get; private set; }
    public bool Rolling => _body.Propping;

    /// <summary>The user asks for one of her dice (the inventory's button). Null: she is at it; otherwise why she cannot.</summary>
    public string? AskRoll(string id)
    {
        const string busy = "she is busy: try again in a moment";
        if (Finds.ById(id) is not { Sides: > 0 } die || Collection.Count(id) == 0) return "she has no such die";
        if (_body.Asleep) return "she is hidden";
        if (_body.State != BodyController.BodyState.Ground) return "she needs to be on the ground";
        if (_busy) return busy;
        var started = false;
        BeginProp(die, plan => started = _body.AskedShowProp(plan), true);
        return started ? null : busy;
    }

    void InitProps()
    {
        _body.PropOnWander = () => BeginProp(null, _body.ShowProp);
        _body.PropFirst = LookOnPause;
    }

    void ExitProps() => _body.PropOnWander = _body.PropFirst = null;

    /// <summary>Picks a kept thing (or takes <paramref name="forced"/>), works out her line, and hands the look to <paramref name="start"/>.</summary>
    bool BeginProp(Finds.Find? forced, Func<BodyController.PropPlan, bool> start, bool? toss = null)
    {
        if (_body.Asleep || _busy) return false;
        if (forced == null && _bubble.Showing) return false;                          // not in the middle of saying something
        var find = forced;
        if (find == null)
        {
            var kept = Finds.All.Where(f => (!f.Made || f.Joke || f.Gift) && Collection.Count(f.Id) > 0).ToList();        // not the weapons: far too big for a hand
            var dice = kept.Where(f => f.Sides > 0).ToList();
            if (dice.Count > 0 && _body.State == BodyController.BodyState.Ground && _rng.Randf() < Finds.DiceChance) kept = dice;   // now and then she wants a number
            if (kept.Count > 1) kept.RemoveAll(f => f.Id == LastProp?.Id);              // not the same one twice running
            kept.RemoveAll(f => Shop.Looks.ContainsKey(f.Id));                          // bought and not looked over yet: that comes first
            if (kept.Count == 0) return false;                                         // nothing in her pouch yet
            find = kept[_rng.RandiRange(0, kept.Count - 1)];
        }
        if (BodySprite.FindPicture(find.Id) is not { } picture) return false;
        var die = find.Sides > 0 && _body.State == BodyController.BodyState.Ground;                  // a die is thrown, not admired
        var line = die ? Finds.DiceThrowLine(find, _rng.Randf) : LookLine(find);
        var seconds = SpeechBubble.ReadTime(line);
        var count = Math.Max(1, Collection.Count(find.Id));
        return start(new BodyController.PropPlan(picture, seconds,
            Shown: () =>
            {
                LastProp = find;
                LastPropLine = line;
                if (line.Length > 0) _bubble.Say(line, seconds);
                Changed?.Invoke();
            },
            Throw: die || (toss ?? _rng.Randf() < ThrowChance),
            Thrown: () => { if (!die) SayProp(Finds.TossLine(find, count, _rng.Randf)); },
            Fetched: () => SayProp(die ? Finds.DiceFetchedLine(find, _rng.Randf) : Finds.FetchedLine(find, count, _rng.Randf)),
            Landed: !die ? null : () =>
            {
                LastDie = find;
                LastRoll = _rng.RandiRange(1, find.Sides);                         // the number comes up when it lands
                Rolls++;
                SayProp(Finds.DiceRollLine(find, LastRoll, _rng.Randf));
                Changed?.Invoke();
            }));
    }

    /// <summary>What she says as she looks at it: now and then one of its facts, otherwise one of her pouch lines.</summary>
    string LookLine(Finds.Find find)
    {
        var count = Math.Max(1, Collection.Count(find.Id));
        if (find.Trivia.Length == 0 || _rng.Randf() >= Finds.AdmireFactChance) return Finds.AdmireLine(find, count, _rng.Randf);
        var told = _factsTold.GetValueOrDefault(find.Id);
        _factsTold[find.Id] = told + 1;
        return Finds.FactLine(find, count + told, _rng.Randf);     // digging told the ones before: go on from there
    }

    readonly Dictionary<string, int> _factsTold = new();     // find id -> facts told while looking at it, this run

    void SayProp(string line)
    {
        LastPropLine = line;
        SayAfter(line, 5);
    }

    /// <summary>Debug: she throws one of her dice now (a random one of any kind, owned or not) and reads out the number.</summary>
    public string DebugDice()
    {
        var all = Finds.All.Where(f => f.Sides > 0).ToList();
        if (all.Count == 0) return "there are no dice in finds.json";
        var die = all[_rng.RandiRange(0, all.Count - 1)];
        if (_body.State != BodyController.BodyState.Ground) return "she must be on the ground to throw a die";
        var said = "she has nothing to show";
        BeginProp(die, plan => { said = _body.DebugShowProp(plan); return true; }, true);
        return $"{die.Name}: {said}";
    }

    /// <summary>Debug: she takes a thing out of her pouch now. <paramref name="what"/>: a find's id, or "" for one she has kept;
    /// <paramref name="toss"/>: she throws it afterwards (true), does not (false), or her own dice decide (null).</summary>
    public string DebugProp(string what = "", bool? toss = false)
    {
        var forced = what.Length == 0 ? null : Finds.ById(what);
        if (what.Length > 0 && forced == null) return $"no find called {what}";
        if (forced == null && Collection.Total == 0) return "her collection is empty: dig something up first, or press one of the names";
        var said = "she has nothing to show";
        BeginProp(forced, plan => { said = _body.DebugShowProp(plan); return true; }, toss);
        return said;
    }
}
