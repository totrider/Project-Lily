using System;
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

    void InitProps() => _body.PropOnWander = () => BeginProp(null, _body.ShowProp);

    void ExitProps() => _body.PropOnWander = null;

    /// <summary>Picks a kept thing (or takes <paramref name="forced"/>), works out her line, and hands the look to <paramref name="start"/>.</summary>
    bool BeginProp(Finds.Find? forced, Func<BodyController.PropPlan, bool> start, bool? toss = null)
    {
        if (_body.Asleep || _busy) return false;
        if (forced == null && _bubble.Showing) return false;                          // not in the middle of saying something
        var find = forced;
        if (find == null)
        {
            var kept = Finds.All.Where(f => !f.Made && Collection.Count(f.Id) > 0).ToList();        // not the weapons: far too big for a hand
            if (kept.Count > 1) kept.RemoveAll(f => f.Id == LastProp?.Id);              // not the same one twice running
            if (kept.Count == 0) return false;                                         // nothing in her pouch yet
            find = kept[_rng.RandiRange(0, kept.Count - 1)];
        }
        if (BodySprite.FindPicture(find.Id) is not { } picture) return false;
        var line = Finds.AdmireLine(find, Math.Max(1, Collection.Count(find.Id)), _rng.Randf);
        var seconds = 2.2 + line.Length * 0.06;
        var count = Math.Max(1, Collection.Count(find.Id));
        return start(new BodyController.PropPlan(picture, seconds,
            Shown: () =>
            {
                LastProp = find;
                LastPropLine = line;
                if (line.Length > 0) _bubble.Say(line, seconds);
                Changed?.Invoke();
            },
            Throw: toss ?? _rng.Randf() < ThrowChance,
            Thrown: () => SayProp(Finds.TossLine(find, count, _rng.Randf)),
            Fetched: () => SayProp(Finds.FetchedLine(find, count, _rng.Randf))));
    }

    void SayProp(string line)
    {
        LastPropLine = line;
        if (line.Length > 0 && !_body.Asleep) _bubble.Say(line, 1.6 + line.Length * 0.05);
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
