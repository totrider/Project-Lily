using System;
using System.Collections.Generic;
using System.Linq;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Cooking (assets/data/cooking.json): she brings ingredients up from her dumpster dives, and with them and a frying pan she
/// forged she now and then cooks pancakes or waffles over a little fire (BodyController.Cook.cs). The food goes into her food stash,
/// or she eats them there and then when she is worn out. The ingredients are used up only when the food is done. Needs no
/// contract.
/// </summary>
public partial class Brain
{
    bool _cookWired;

    public CookingData CookingData { get; set; } = CookingData.Load();
    /// <summary>What she cooked last; null until it is done.</summary>
    public FoodData.Food? LastDish { get; private set; }

    /// <summary>Gives her ingredients to find and things to cook (after <see cref="StartFood"/>).</summary>
    public void StartCooking()
    {
        _cookWired = true;
        _body.CookChance = CookingData.Chance;
        _body.CookCooldown = CookingData.Cooldown;
        _body.CookOnWander = () => !_busy && !_bubble.Showing && Cookable() is { } recipe && BeginCook(recipe, _body.Cook);
    }

    void ExitCooking()
    {
        if (!_cookWired) return;
        _cookWired = false;
        _body.CookOnWander = null;
    }

    /// <summary>A line for a moment of cooking; the recipe's own where it has one.</summary>
    string CookLine(string moment, CookingData.Recipe? recipe = null)
    {
        if (recipe?.Say?.GetValueOrDefault(moment) is not { Length: > 0 } lines && !CookingData.Lines.TryGetValue(moment, out lines) || lines.Length == 0) return "";
        return lines[_rng.RandiRange(0, lines.Length - 1)];
    }

    /// <summary>One of the recipes she has the tool and the ingredients for, rather one that makes a change from what she has
    /// stashed and eaten lately; null = none.</summary>
    public CookingData.Recipe? Cookable()
    {
        var can = CookingData.Recipes.Where(r => Equipped(r) && CookingData.Resolve(r, Pantry.Stock) != null).ToList();
        return Weighted(can, r => FestiveDish(r.Makes) * (FoodData.ById(r.Makes) is { } dish ? Appetite(dish) : 1) / (1 + Pantry.Count(r.Makes)));
    }

    /// <summary>After a dive: now and then ingredients too. Returns what she says about them ("" = none).</summary>
    string HaulIngredients()
    {
        var all = CookingData.Ingredients.Where(i => i.Haul).ToList();
        if (!_cookWired || all.Count == 0 || _rng.Randf() >= CookingData.HaulChance) return "";
        var n = _rng.RandiRange(CookingData.HaulCount.Min, CookingData.HaulCount.Max);
        var got = new System.Collections.Generic.List<string>();
        for (var i = 0; i < n; i++)
        {
            // the ones she has fewest of are likelier, so a full recipe does not take for ever
            double Weight(CookingData.Ingredient x) => 1.0 / Math.Pow(1 + Pantry.Stock(x.Id), 2);
            var roll = _rng.Randf() * all.Sum(Weight);
            var thing = all.FirstOrDefault(x => (roll -= Weight(x)) <= 0) ?? all[^1];
            Pantry.AddStock(thing.Id);
            got.Add(thing.A);
        }
        return CookLine("haul").Replace("{things}", string.Join(" and ", got.Distinct()));
    }

    bool BeginCook(CookingData.Recipe recipe, Func<BodyController.CookPlan, bool> start)
    {
        if (_body.Asleep || _busy || FoodData.ById(recipe.Makes) is not { } dish) return false;
        var jug = recipe.Tool == CookingData.Jug;
        BodyController.CampKit? kit = null;
        var madeIn = MadeIn(recipe);
        var pot = madeIn == CookingData.Pot ? PotKitFor(recipe) : null;
        var oven = madeIn == CookingData.Oven ? OvenKitFor(recipe) : null;
        var iron = madeIn == CookingData.Iron ? IronKitFor() : null;
        if (recipe.Tool == CookingData.Oven && oven == null) return false;       // (the pan will not do)
        var own = pot != null ? "pot" : oven != null ? "oven" : iron != null ? "iron" : "";      // her line about it
        Godot.Texture2D? inBowl = null;
        var bowlLine = "";
        if (recipe.With.Length > 0)
        {
            if (CampKitFor(recipe, wrong => Say(wrong, 2.6, "dig_toss", after: true)) is not { } camp) return false;
            (kit, dish, inBowl, bowlLine) = camp;
        }
        var show = kit?.Show.Length > 0;
        if (show) own = "show";
        Godot.Texture2D? empty = null;
        if (kit == null && InBowl(dish.Id) is { } ladled) (inBowl, empty, bowlLine) = ladled;      // a soup out of the pot goes into a bowl of hers
        else if (kit?.Kind == "bowl") empty = kit.Pictures[0];
        var pan = (kit != null ? inBowl : null) ?? BodySprite.Part(jug ? "cook_jug_00.png" : "cook_pan_00.png");
        var batter = (kit != null ? inBowl : null) ?? BodySprite.Part(jug ? "cook_jug_01.png" : $"cook_{recipe.Pan}_00.png");
        var golden = (kit != null ? inBowl : null) ?? BodySprite.Part(jug ? $"food_{dish.Id}_00.png" : $"cook_{recipe.Pan}_01.png");
        var served = inBowl ?? (iron != null ? HeartPicture(dish.Id) : null) ?? BodySprite.FoodPicture(dish.Id);
        var fire = Enumerable.Range(0, 8).Select(i => BodySprite.Part($"cook_fire_{i:00}.png")).ToList();
        if (CookingData.Resolve(recipe, Pantry.Stock) is not { } used) return false;
        var feed = used.SelectMany(n => Enumerable.Repeat(BodySprite.Part($"ingredient_{n.Key}_00.png"), n.Value)).ToList();
        var flips = recipe.Flips ?? CookingData.Flips;
        if (pan == null || batter == null || golden == null || served == null || fire.Any(f => f == null) || feed.Any(f => f == null)) return false;
        var moves = kit == null && pot == null && oven == null && iron == null ? PanMovesFor(recipe) : null;
        MoodTick();
        var eat = Energy < CookingData.EatBelow;
        LastDish = null;
        var made = false;

        void Say(string moment, double seconds, string face = "", bool after = false)      // after: once the line before it has been read
        {
            var on = Refs.Has($"cook_{moment}_{recipe.Id}") ? $"cook_{moment}_{recipe.Id}" : $"cook_{moment}";      // now and then a nod: this dish's own, else a general one
            if ((MomentLine(on) ?? CookLine(moment, recipe)).Replace("{dish}", moment is "start" or "pot" or "oven" or "iron" or "show" ? FoodData.ById(recipe.Makes)!.Name : dish.Name) is { Length: > 0 } line)
            {
                if (after) SayAfter(line, 5, _body.FindLift); else _bubble.Say(line, seconds, _body.FindLift);
            }
            if (face.Length > 0) Face(face);
        }

        return start(new BodyController.CookPlan(pan, fire!, feed!, batter, golden, served,
            _rng.RandiRange(flips.Min, flips.Max), moves == null && _rng.Randf() < CookingData.OnHead, eat,
            Started: () => Say(own.Length > 0 && (show || _rng.Randf() < 0.5f) ? own : "start", 2.0, "dig_ponder"),
            Poured: () => { if (!show) Say("pour", 2.2, after: true); },      // (the show has its own words)
            Flipped: () =>
            {
                if (pot != null) { if (_body.CookFlips % 3 == 2 && !_bubble.Showing) Say("stir", 1.4); return; }
                if (!_bubble.Showing) Say(kit == null || recipe.Say?.ContainsKey("flip") == true ? "flip" : kit.Kind == "stick" ? "turn" : "toss", 0.9);
            },
            OnHead: () => Say(kit == null ? "head" : "leaf", 2.4, "dig_toss", after: true),
            Served: () =>
            {
                if (!Pantry.Cook(used, dish.Id)) return;
                made = true;
                LastDish = dish;
                Practise(Skills.Cooking, "dish");
                if (bowlLine.Length > 0 && _rng.Randf() < (kit != null ? 0.5f : 0.25f)) { _bubble.Say(bowlLine, 2.6, _body.FindLift); Face("dig_keep"); }
                else Say(LastMishap == "burnt" && kit != null ? "burnt_done" : "done", 2.6, "dig_keep");
                Changed?.Invoke();
            },
            Ended: done =>
            {
                if (!done || !made) return;
                if (eat && Pantry.Eat(dish.Id))
                {
                    // (only one line can wait its turn: about the taste, or about what it does for her)
                    var buffed = Ate(dish);
                    if (BiteCoin(dish) is { Length: > 0 } clink) { SayAfter(clink); Face("dumpling_coin"); }
                    else if (buffed.Length > 0 && _rng.Randf() < 0.5f) { SayAfter(buffed); Face("dig_keep"); }
                    else Say(LastMishap == "burnt" && kit != null ? "burnt_eat" : "eat", 2.0, "dig_keep", after: true);
                }
                else Say("stash", 2.0, after: true);
                Changed?.Invoke();
            },
            Jug: jug, Breath: recipe.Fiery ? Enumerable.Range(0, 4).Select(i => BodySprite.Part($"cook_flame_{i:00}.png")).OfType<Godot.Texture2D>().ToList() : null, Kit: kit,
            Pot: pot, Tasted: () => Say("taste", 2.2, "dig_keep", after: true),
            Oven: oven, Iron: iron, Moment: moment =>
            {
                if (moment is "hot" or "peek_done" or "shut" or "fell") Say(moment, 1.8, moment == "shut" ? "" : "dig_keep", after: true);
                else if (!_bubble.Showing) Say(moment, 1.6, moment == "peek" ? "dig_ponder" : "");
            }, Empty: empty, Moves: moves));
    }

    /// <summary>How this dish moves in the pan, if it is not flipped whole; null = it is (or pictures are missing).</summary>
    static BodyController.PanMoves? PanMovesFor(CookingData.Recipe recipe)
    {
        if (recipe.Moves is not ("toss" or "turn" or "shake")) return null;
        Godot.Texture2D[] Bits(string raw) => recipe.Moves != "toss" ? Array.Empty<Godot.Texture2D>()
            : Enumerable.Range(0, 8).Select(i => BodySprite.Part($"toss_{recipe.Pan}{raw}_{i:00}.png")).OfType<Godot.Texture2D>().ToArray();
        var (raw, done) = (Bits("_raw"), Bits(""));
        if (recipe.Moves == "toss" && (raw.Length < 8 || done.Length < 8)) return null;
        return new BodyController.PanMoves(recipe.Moves, raw, done, BodySprite.Part($"cook_{recipe.Pan}_02.png"));
    }

    /// <summary>What she has to cook with; for the debug window.</summary>
    public string CookingSummary()
    {
        var have = string.Join(", ", CookingData.Ingredients.Select(i => $"{i.Name} {Pantry.Stock(i.Id)}"));
        var pan = Collection.Count("frying_pan") > 0;
        var jug = Collection.Count(CookingData.Jug) > 0;
        return $"{have}; frying pan: {(pan ? "yes" : "no (she forges it from iron ore, coal and a stick)")}; jug: {(jug ? "yes" : "no (from a bottle, a tin can and a stick)")}; copper pot: {(Collection.Count(CookingData.Pot) > 0 ? "yes" : "no (from copper, wire and coal)")}"
            + $"; dragon oven: {(Collection.Count(CookingData.Oven) > 0 ? "yes" : "no (from clay, flint and coal)")}; waffle iron: {(Collection.Count(CookingData.Iron) > 0 ? "yes" : "no (from iron ore and wire)")}"
            + string.Concat(CookingData.Borrow.Select(b => $"; {b.Key}: {(string.Join(", ", b.Value.Where(x => Collection.Count(x.Id) > 0).Select(x => Finds.ById(x.Id)?.Name)) is { Length: > 0 } mine ? mine : "none")}"));
    }

    /// <summary>Debug: she cooks now, in the pan or (<paramref name="better"/>) in the pot, oven or iron it belongs in; that and the ingredients are given to her first if she lacks them.</summary>
    public string DebugCook(string id = "pancakes", bool better = false)
    {
        if (!_cookWired || CookingData.Recipes.Count == 0) return "no cooking in this mode";
        if (_body.Asleep || _busy) return "she is busy";
        if (CookingData.Recipes.FirstOrDefault(r => r.Id == id) is not { } recipe) return $"no recipe called {id}";
        if (recipe.With.Length > 0) { if (Borrow(recipe.With) == null) Collection.Add(CookingData.Borrow[recipe.With][0].Id); }
        else if (better && recipe.Better.Length > 0) { if (Collection.Count(recipe.Better) == 0) Collection.Add(recipe.Better); }
        else if (Collection.Count(recipe.Tool) == 0) Collection.Add(recipe.Tool);
        _panInstead = !better;
        foreach (var (need, n) in recipe.Needs)
        {
            var thing = CookingData.Groups.TryGetValue(need, out var g) ? g.Of[0] : need;
            while (CookingData.Have(need, Pantry.Stock) < n) Pantry.AddStock(thing);
        }
        var said = "she has no picture for what she cooks with";
        BeginCook(recipe, plan => { said = _body.DebugCook(plan); return true; });
        _panInstead = false;
        return said;
    }

    /// <summary>Debug: one of every ingredient into her larder.</summary>
    public string DebugStock()
    {
        foreach (var i in CookingData.Ingredients) Pantry.AddStock(i.Id);
        Changed?.Invoke();
        return CookingSummary();
    }
}
