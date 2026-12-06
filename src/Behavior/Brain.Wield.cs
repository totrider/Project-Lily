using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Practice: now and then, on the ground, she takes one of the weapons she has forged from behind her back, holds it, swings
/// it a few times and puts it away (the moves: BodyController.Wield; chance, cooldown and her lines: finds.json 'wield').
/// Which swings depends on how the weapon is held: one hand = a slash or two, two hands = an overhead chop, great = one heavy
/// swing into the ground. Nothing is hit yet. Needs no contract.
/// </summary>
public partial class Brain
{
    /// <summary>The weapon she had out last and what she said about it.</summary>
    public Finds.Find? LastWield { get; private set; }
    public string LastWieldLine { get; private set; } = "";

    void InitWield()
    {
        _body.WieldChance = Finds.WieldChance;
        _body.WieldCooldown = Finds.WieldCooldown;
        _body.WieldOnWander = () => BeginWield(null, _body.Wield);
    }

    void ExitWield() => _body.WieldOnWander = null;

    /// <summary>The swings she does with a weapon of this class, in order.</summary>
    List<string> SwingsFor(string cls)
    {
        var has = _body.WieldSwings(cls).ToList();
        var plan = new List<string>();
        void Add(string name) { if (has.Contains(name)) plan.Add(name); }
        switch (cls)
        {
            case "one":
                Add("slash");
                if (_rng.Randf() < 0.6f) Add("backslash");
                if (_rng.Randf() < 0.35f) Add("slash");
                break;
            case "two":
                Add("chop");
                if (_rng.Randf() < 0.4f) Add("chop");
                break;
            default:
                Add("heavy");
                break;
        }
        if (plan.Count == 0 && has.Count > 0) plan.Add(has[0]);
        return plan;
    }

    /// <summary>Picks one of the weapons she has made (or takes <paramref name="forced"/>) and hands the go to <paramref name="start"/>.</summary>
    bool BeginWield(Finds.Find? forced, Func<BodyController.WieldPlan, bool> start)
    {
        if (_body.Asleep || _busy) return false;
        if (forced == null && _bubble.Showing) return false;
        var weapon = forced;
        if (weapon == null)
        {
            var mine = Finds.All.Where(f => f.Made && Collection.Count(f.Id) > 0 && _body.WieldClass(f.Id) != null).ToList();
            if (mine.Count > 1) mine.RemoveAll(f => f.Id == LastWield?.Id);                 // not the same one twice running
            if (mine.Count == 0) return false;
            weapon = mine[_rng.RandiRange(0, mine.Count - 1)];
        }
        if (_body.WieldClass(weapon.Id) is not { } cls || BodySprite.FindPicture(weapon.Id) is not { } picture) return false;
        var line = Finds.WieldLine(weapon, cls, _rng.Randf);
        var after = Finds.WieldAfterLine(weapon, cls, _rng.Randf);
        var seconds = 1.0 + line.Length * 0.045;
        return start(new BodyController.WieldPlan(weapon.Id, picture, SwingsFor(cls), seconds,
            Shown: () =>
            {
                LastWield = weapon;
                LastWieldLine = line;
                if (line.Length > 0) _bubble.Say(line, seconds + 0.6);
            },
            Ended: done =>
            {
                if (!done || after.Length == 0) return;
                _bubble.Say(after, 1.6 + after.Length * 0.05);
                Face("dig_keep");
            }));
    }

    /// <summary>
    /// Debug: she takes a weapon out and swings it now. <paramref name="what"/>: a weapon's id (lent if she has not made it),
    /// "small" / "great" for a random weapon of that size, or "" for one of her own.
    /// </summary>
    public string DebugWield(string what = "")
    {
        Finds.Find? forced = null;
        if (what is "small" or "great")
        {
            var pool = Finds.All.Where(f => f.Made && f.Great == (what == "great") && _body.WieldClass(f.Id) != null).ToList();
            if (pool.Count == 0) return $"there is no {what} weapon she can hold";
            forced = pool[_rng.RandiRange(0, pool.Count - 1)];
        }
        else if (what.Length > 0)
        {
            if ((forced = Finds.ById(what)) == null) return $"no find called {what}";
            if (_body.WieldClass(forced.Id) == null) return $"{forced.Name} is not something she can hold and swing (the two guns are aimed, not swung: not built yet)";
        }
        else if (!Finds.All.Any(f => f.Made && Collection.Count(f.Id) > 0 && _body.WieldClass(f.Id) != null))
            return "she has not made a weapon she can swing yet: forge one, or use the small / great buttons";
        if (_body.Asleep || _busy) return "she is busy";
        var said = "she has no picture for it";
        Finds.Find? picked = forced;
        BeginWield(forced, plan =>
        {
            picked ??= Finds.ById(plan.Weapon);
            said = $"{_body.DebugWield(plan)}: {Finds.ById(plan.Weapon)?.Name} ({_body.WieldClass(plan.Weapon)}; {string.Join(", ", plan.Swings)})";
            return true;
        });
        return said;
    }
}
