using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Her cube: when she has spares of a find (finds.json 'cube': 'needs' to put in, 'keeps' to keep back) she now and then takes
/// the cube out of her pouch, drops three of them in and gets one better thing out: one rarity up, of the same category when
/// that has one. The same junk three times over becomes something ordinary that is not junk. The rules are <see cref="Finds"/>'s,
/// the moves the body's (BodyController.Cube: the loot box staging with things flying in first). The collection changes in one
/// go, at the moment the new thing comes out: a run that is cut short before that costs her nothing. Needs no contract.
/// </summary>
public partial class Brain
{
    /// <summary>The last exchange: what went in (and how many), and what came out. Null until the new thing has come out.</summary>
    public (Finds.Find In, int Count, Finds.Find Out)? LastCube { get; private set; }

    void InitCube()
    {
        _body.CubeChance = Finds.CubeChance;
        _body.CubeCooldown = Finds.CubeCooldown;
        _body.CubeOnWander = () => BeginForge(null, _body.Cube) || BeginCube(null, _body.Cube);      // a weapon she can make comes first
    }

    void ExitCube() => _body.CubeOnWander = null;

    /// <summary>
    /// Picks one of the finds she has spares of (or takes <paramref name="forced"/>), works out what comes out and hands the
    /// run to <paramref name="start"/>. False when there is nothing to cube or she is busy.
    /// </summary>
    bool BeginCube(Finds.Find? forced, Func<BodyController.DigPlan, bool> start)
    {
        if (_body.Asleep || _busy) return false;
        if (forced == null && _bubble.Showing) return false;
        var options = Finds.Cubable(Collection);
        var input = forced ?? (options.Count == 0 ? null : options[_rng.RandiRange(0, options.Count - 1)]);
        if (input == null || Collection.Count(input.Id) < Finds.CubeNeeds || Finds.CubeResult(input, _rng.Randf) is not { } result) return false;
        var closed = BodySprite.FindPicture("cube");
        var thing = BodySprite.FindPicture(input.Id);
        var made = BodySprite.FindPicture(result.Id);
        if (closed == null || thing == null || made == null) return false;
        var tier = Finds.RarityOf(result);
        var needs = Finds.CubeNeeds;
        var startLine = Reference("cube", Refs.Chance) is { } e ? e.Say[_rng.RandiRange(0, e.Say.Length - 1)] : Finds.CubeStartLine(input, _rng.Randf);
        var startSeconds = 1.8 + startLine.Length * 0.045;
        var said = Finds.Line(result, Collection.Count(result.Id) + 1, _rng.Randf);
        var hold = 2.0 + said.Length * 0.05 + tier.Hold;
        var item = new BodyController.DigItem(made, hold + 0.2, () =>
        {
            // the exchange itself, in one go
            if (!Collection.Take(input.Id, needs)) return;
            Collection.Add(result.Id);
            Practise(Skills.Crafting, "cube");
            LastCube = (input, needs, result);
            LastFind = result;
            LastFindLine = said;
            LastVerdict = true;
            if (said.Length > 0) _bubble.Say(said, hold, _body.FindLift);
            Face(result.Junk ? "dig_junk" : $"dig_{tier.Id}");
            Changed?.Invoke();
        }, tier.Colour, Finds.Excitement(result));
        LastCube = null;
        return start(new BodyController.DigPlan(0, closed, true, startSeconds + 0.2,
            Shown: () =>
            {
                if (startLine.Length > 0) _bubble.Say(startLine, startSeconds, _body.FindLift);
                Face("dig_ponder");
            },
            Excitement: 0,
            Glow: Finds.LevelColour,
            Loot: new[] { item },
            Opened: BodySprite.FindPicture("cube_open"),
            Opening: () =>
            {
                var opening = Finds.CubeOpeningLine(_rng.Randf);
                if (opening.Length > 0) _bubble.Say(opening, 1.1, _body.FindLift);
            },
            Emptied: () =>
            {
                var done = Finds.CubeDoneLine(_rng.Randf);
                if (done.Length > 0) _bubble.Say(done, 1.6 + done.Length * 0.05);
                Face("dig_keep");
            },
            Feed: Enumerable.Repeat(thing, needs).ToArray()));
    }

    /// <summary>What she could put into the cube right now, for the debug window.</summary>
    public string CubeSummary()
    {
        var options = Finds.Cubable(Collection);
        if (options.Count == 0) return $"nothing to cube: {Finds.CubeNeeds} go in, on top of her stockpile of that find (and of what she is saving up for)";
        return "she could cube: " + string.Join(", ", options.Select(f =>
            $"{f.Name} x{Collection.Count(f.Id)} -> {(f.Junk ? Finds.Rarities[Math.Min(Finds.CubeJunkTo, Finds.Rarities.Count - 1)].Id : Finds.Rarities[f.Rarity + 1].Id)}"));
    }

    /// <summary>
    /// Debug: she uses the cube now. <paramref name="what"/>: a find's id (she is given the copies she lacks first), or "" for
    /// one of the finds she has spares of.
    /// </summary>
    public string DebugCube(string what = "")
    {
        Finds.Find? forced = null;
        if (what.Length > 0)
        {
            if ((forced = Finds.ById(what)) == null) return $"no find called {what}";
            if (!Finds.CanCube(forced)) return $"{forced.Name} cannot be cubed: there is nothing better";
            for (var i = Collection.Count(forced.Id); i < Finds.CubeNeeds + Finds.CubeKeep(forced) + Finds.Reserved(forced.Id, Collection); i++) Collection.Add(forced.Id);
        }
        else if (Finds.Cubable(Collection).Count == 0) return CubeSummary();
        if (_body.Asleep || _busy) return "she is busy";
        var said = "she has no picture for the cube or for what goes in";
        BeginCube(forced, plan => { said = _body.DebugCube(plan); return true; });
        return said;
    }
}
