using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Forging: weapons are not dug up, she makes them in her cube. Each has a recipe of finds (finds.json: the weapon's 'recipe',
/// rules and lines under 'forge'); when she owns none of it and has every ingredient with some to spare, a use of the cube
/// forges it: the ingredients fly in, it rattles, and the weapon comes out, held up behind her raised hands. Each weapon is
/// made once. The rules are <see cref="Finds"/>'s, the moves the body's (BodyController.Cube). The collection changes in one
/// go, at the moment the weapon comes out: a run that is cut short before that costs her nothing. Needs no contract.
/// </summary>
public partial class Brain
{
    /// <summary>The weapon she forged last. Null until it has come out of the cube.</summary>
    public Finds.Find? LastForge { get; private set; }

    /// <summary>
    /// Picks one of the weapons she can make (or takes <paramref name="forced"/>) and hands the run to <paramref name="start"/>.
    /// False when there is nothing to forge or she is busy.
    /// </summary>
    bool BeginForge(Finds.Find? forced, Func<BodyController.DigPlan, bool> start)
    {
        if (_body.Asleep || _busy) return false;
        if (forced == null && _bubble.Showing) return false;
        var options = Finds.Forgeable(Collection);
        if (options.Any(w => Finds.OnTheList(w.Id, Collection))) options.RemoveAll(w => !Finds.OnTheList(w.Id, Collection));      // what she is saving for comes first, and what that takes
        var weapon = forced ?? (options.Count == 0 ? null : options[_rng.RandiRange(0, options.Count - 1)]);
        if (weapon?.Recipe == null || Finds.ForgeMissing(weapon, Collection).Count > 0) return false;
        var made = BodySprite.FindPicture(weapon.Id);
        if (made == null) return false;
        var tier = Finds.RarityOf(weapon);
        var said = Finds.Line(weapon, 1, _rng.Randf);
        var recipe = weapon.Recipe;
        LastForge = null;
        return CubeUp(recipe, made, tier, Finds.Excitement(weapon), MomentLine("forge") ?? Finds.ForgeStartLine(weapon, _rng.Randf), said, () =>
        {
            Collection.Add(weapon.Id);
            Collection.SetSaved(weapon.Id, false);
            Practise(Skills.Crafting, "forge");
            LastForge = weapon;
            LastFind = weapon;
            LastFindLine = said;
            LastVerdict = true;
        }, start, scene: true);
    }

    /// <summary>
    /// The cube run of anything made from a recipe: the ingredients fly in, it rattles and <paramref name="made"/> comes out,
    /// held up behind her raised hands. The ingredients go and <paramref name="done"/> is called in one go, at that moment.
    /// </summary>
    bool CubeUp(IReadOnlyDictionary<string, int> recipe, Texture2D made, Finds.Rarity tier, int excitement, string startLine, string said,
        Action done, Func<BodyController.DigPlan, bool> start, bool scene = false)
    {
        var closed = BodySprite.FindPicture("cube");
        if (closed == null) return false;
        var feed = new List<Texture2D>();
        foreach (var (id, n) in recipe)
        {
            if (BodySprite.FindPicture(id) is not { } picture) return false;
            feed.AddRange(Enumerable.Repeat(picture, n));
        }
        var startSeconds = SpeechBubble.ReadTime(startLine);
        var hold = SpeechBubble.ReadTime(said) + tier.Hold;
        var item = new BodyController.DigItem(made, hold + 0.2, () =>
        {
            // the making itself, in one go: nothing is taken unless everything is there
            if (recipe.Any(r => Collection.Count(r.Key) < r.Value)) return;
            foreach (var (id, n) in recipe) Collection.Take(id, n);        // an upgrade uses its weapons up; she can make them again
            done();
            if (said.Length > 0) _bubble.Say(said, hold, _body.FindLift);
            Face($"dig_{tier.Id}");
            Changed?.Invoke();
        }, tier.Colour, excitement, Aloft: true);
        return start(new BodyController.DigPlan(0, closed, true, startSeconds + 0.2,
            Shown: () =>
            {
                if (startLine.Length > 0) _bubble.Say(startLine, startSeconds, _body.FindLift);
                Face("dig_ponder");
            },
            Excitement: 0,
            Glow: tier.Colour,
            Loot: new[] { item },
            Opened: BodySprite.FindPicture("cube_open"),
            Opening: () =>
            {
                var opening = Finds.ForgeOpeningLine(_rng.Randf);
                if (opening.Length > 0) _bubble.Say(opening, 1.1, _body.FindLift);
            },
            Emptied: () =>
            {
                var after = Finds.ForgeDoneLine(_rng.Randf);
                if (after.Length > 0) _bubble.Say(after);
                Face("dig_keep");
            },
            Feed: feed,
            Lock: scene ? BodyController.DigLock.Opening : BodyController.DigLock.None));
    }

    /// <summary>A weapon, or a tool she holds as one (the guns); not the frying pan.</summary>
    bool IsArm(Finds.Find f) => f.Category == "weapon" || f.Category == "tool" && _body.WieldClass(f.Id) != null;

    static string RecipeText(Finds finds, Finds.Find weapon) => weapon.Recipe == null ? ""
        : string.Join(", ", weapon.Recipe.Select(r => $"{r.Value} {finds.ById(r.Key)?.Name ?? r.Key}"));

    /// <summary>What she is saving for, what she has to make first and what is still to be found; for the debug window.</summary>
    public string SavingSummary()
    {
        var goals = Finds.Goals(Collection);
        return goals.Count == 0 ? "she is not saving up for anything" : string.Join((char)10, goals.Select(g =>
        {
            var lacks = Finds.StillToFind(g, Collection);
            return $"{g.Name}: " + (g.First.Count > 0 ? $"first makes {string.Join(", ", g.First.Select(f => f.Name))}; " : "")
                + (lacks.Count == 0 ? "has all the things for it" : $"still to find {string.Join(", ", lacks.Select(m => $"{m.More} {m.Thing.Name}"))}");
        }));
    }

    /// <summary>Debug: she digs up something she still lacks for what she is saving for.</summary>
    public string DebugDigWanted()
    {
        var lacks = Finds.Goals(Collection).SelectMany(g => Finds.StillToFind(g, Collection)).ToList();
        return lacks.Count == 0 ? SavingSummary() : DebugDig(lacks[_rng.RandiRange(0, lacks.Count - 1)].Thing.Id);
    }

    /// <summary>What she could forge right now, how many weapons she has, and what the nearest one still lacks; for the debug window.</summary>
    public string ForgeSummary()
    {
        var weapons = Finds.All.Where(f => IsArm(f) && f.Recipe != null).ToList();
        if (weapons.Count == 0) return "there is nothing to forge (no find has a recipe)";
        var has = weapons.Count(w => Collection.Count(w.Id) > 0);
        var can = Finds.Forgeable(Collection);
        var head = $"she has made {has} of {weapons.Count} weapons";
        if (can.Count > 0) return $"{head}; she could forge: {string.Join(", ", can.Select(w => w.Name))}";
        var nearest = weapons.Where(w => Collection.Count(w.Id) == 0)
            .OrderBy(w => Finds.ForgeMissing(w, Collection).Sum(m => m.More)).FirstOrDefault();
        if (nearest == null) return $"{head}: all of them";
        return $"{head}; nothing she can forge now (a recipe's things, and her stockpile on top). Nearest: {nearest.Name}, still needs "
            + string.Join(", ", Finds.ForgeMissing(nearest, Collection).Select(m => $"{m.More} {m.Thing.Name}"));
    }

    /// <summary>
    /// Debug: she forges now. <paramref name="what"/>: a weapon's id (she is given the ingredients she lacks first, and it is
    /// made even if she has one), "?" for a weapon she does not have yet (ingredients given), "small" / "great" for a random
    /// weapon of that size (one she lacks if there is one; ingredients given), with <paramref name="hanging"/> only one that
    /// has something hanging from it, or "" for one she can make herself.
    /// </summary>
    public string DebugForge(string what = "", bool hanging = false)
    {
        Finds.Find? forced = null;
        if (what == "?" || what == "shield" || IsWeaponKind(what))
        {
            var pool = Finds.All.Where(f => IsArm(f) && f.Recipe != null && (what == "?" || (what == "shield" ? _body.IsShield(f.Id) : SizeIs(f, what)))
                && (!hanging || _body.HangingFinds.Contains(f.Id))).ToList();
            if (pool.Count == 0) return $"there is no such weapon ({what}{(hanging ? ", with something hanging" : "")})";
            var lacking = pool.Where(f => Collection.Count(f.Id) == 0).ToList();
            if (lacking.Count == 0 && what == "?") return "she has made every weapon";
            if (lacking.Count > 0) pool = lacking;
            forced = pool[_rng.RandiRange(0, pool.Count - 1)];
        }
        else if (what.Length > 0 && (forced = Finds.ById(what)) == null) return $"no find called {what}";
        if (forced != null)
        {
            if (forced.Recipe == null) return $"{forced.Name} is not forged: it has no recipe";
            foreach (var (thing, more) in Finds.ForgeMissing(forced, Collection))
                for (var i = 0; i < more; i++) Collection.Add(thing.Id);
        }
        else if (Finds.Forgeable(Collection).Count == 0) return ForgeSummary();
        if (_body.Asleep || _busy) return "she is busy";
        var said = "she has no picture for the cube, the weapon or what goes in";
        var weapon = forced;
        BeginForge(forced, plan => { said = _body.DebugCube(plan); return true; });
        return weapon == null ? said : $"{said}: {weapon.Name} from {RecipeText(Finds, weapon)}";
    }
}
