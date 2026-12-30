using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// Dishes that need nothing forged: on a stick, in a bowl, cut with one of her blades (cooking.json 'borrow', and 'with' on a
/// recipe). The stick, bowl or blade is only borrowed: it is not used up, and which one it was is not remembered. One she owns
/// is picked anew each time she makes such a dish, and a bowl again when she eats it. The moves: BodyController.Camp.cs.
/// </summary>
public partial class Brain
{
    string _nextBorrow = "";                        // debug: this one, whatever the dice
    bool _nextMishap;                               // debug: the next bread burns, the next roll meets the wooden dagger

    /// <summary>What she took for the dish she is making or eating, or took last ("" = nothing yet).</summary>
    public string LastBorrowed { get; private set; } = "";
    /// <summary>What went wrong with the last one: "burnt", "squashed", "" = nothing.</summary>
    public string LastMishap { get; private set; } = "";

    /// <summary>One of the finds she owns that will do as a <paramref name="kind"/> (stick, bowl, knife); null = she has none.</summary>
    public CookingData.Borrowed? Borrow(string kind)
    {
        var mine = CookingData.Borrow.GetValueOrDefault(kind)?.Where(b => Collection.Count(b.Id) > 0).ToList();
        if (mine == null || mine.Count == 0) return null;
        if (mine.FirstOrDefault(b => b.Id == _nextBorrow) is { } asked) return asked;
        var roll = _rng.Randf() * mine.Sum(b => b.Weight);
        return mine.FirstOrDefault(b => (roll -= b.Weight) <= 0) ?? mine[^1];
    }

    /// <summary>Has she got what this dish is made with?</summary>
    public bool Equipped(CookingData.Recipe recipe) =>
        (recipe.With.Length > 0 ? Borrow(recipe.With) != null : Collection.Count(MadeIn(recipe)) > 0)
        && (recipe.Unless.Length == 0 || Borrow(recipe.Unless) == null);

    /// <summary>A salad, soup, stew or porridge in any bowl of hers; null = not that kind of food, or she has no bowl.</summary>
    (Texture2D Full, Texture2D Empty, string Line)? InBowl(string food)
    {
        if (!CookingData.Recipes.Any(r => r.Makes == food && (r.With == "bowl" || r.Better == CookingData.Pot)) || Borrow("bowl") is not { } bowl
            || CampArt.Served(bowl.Id, food) is not { } full || CampArt.Served(bowl.Id) is not { } empty) return null;
        LastBorrowed = bowl.Id;
        return (full, empty, bowl.Say.Length > 0 ? bowl.Say[_rng.RandiRange(0, bowl.Say.Length - 1)] : "");
    }

    /// <summary>What she makes this go at a dish with, and what it becomes; null if she lacks it or a picture is missing.</summary>
    (BodyController.CampKit Kit, FoodData.Food Dish, Texture2D Picture, string BowlLine)? CampKitFor(CookingData.Recipe recipe, Action<string> mishap)
    {
        if (Borrow(recipe.With) is not { } thing || FoodData.ById(recipe.Makes) is not { } dish) return null;
        var wrong = _nextMishap;
        var (id, kind) = (recipe.Id, recipe.With);
        (_nextBorrow, _nextMishap, LastMishap) = ("", false, "");
        LastBorrowed = thing.Id;
        var pictures = new List<Texture2D?>();
        Texture2D? knife = null, dud = null, served = null;
        Godot.Vector2 grip = default, dudGrip = default;
        if (kind == "stick")
        {
            pictures.Add(BodySprite.Part("roast_stick_00.png"));
            for (var i = 0; i < 4; i++) pictures.Add(BodySprite.Part($"roast_{id}_{i:00}.png"));
            if (recipe.Burnt is { } burnt && FoodData.ById(burnt.Makes) is { } black && (wrong || _rng.Randf() < burnt.Chance))
            {
                for (var i = 0; i < 2; i++) pictures.Add(BodySprite.Part($"roast_{burnt.Makes}_{i:00}.png"));
                dish = black;
                LastMishap = "burnt";
            }
        }
        else if (kind == "bowl")
        {
            served = CampArt.Served(thing.Id, id);
            pictures.AddRange(new[] { CampArt.Served(thing.Id), served, BodySprite.Part($"heap_{id}_00.png"), BodySprite.Part("cook_leaf_00.png") });
        }
        else
        {
            pictures.AddRange(new[] { "cook_stump_00", $"roll_{id}_00", $"roll_{id}_01", "roll_squashed_00" }.Select(p => BodySprite.Part(p + ".png")));
            knife = BodySprite.FindPicture(thing.Id);
            if (knife == null || _body.WieldGrip(thing.Id) is not { } held) return null;
            grip = held;
            if (thing.Show) pictures.Add(BodySprite.Part($"roll_{id}_02.png"));
            var (dull, chance) = CookingData.Dud;
            if (!thing.Show && Collection.Count(dull) > 0 && (wrong || _rng.Randf() < chance) && _body.WieldGrip(dull) is { } dullGrip)
            {
                (dud, dudGrip) = (BodySprite.FindPicture(dull), dullGrip);
                if (dud != null) LastMishap = "squashed";
            }
        }
        served ??= BodySprite.FoodPicture(dish.Id);
        if (served == null || pictures.Contains(null)) return null;
        var line = thing.Say.Length > 0 ? thing.Say[_rng.RandiRange(0, thing.Say.Length - 1)] : "";
        return (new BodyController.CampKit(kind, $"{thing.Id} {dish.Id}", pictures!, knife, grip, dud, dudGrip, () => mishap(LastMishap == "burnt" ? "burnt" : "dud"), thing.Show ? thing.Id : ""),
            dish, served, line);
    }

    /// <summary>After a dive: now and then a bowl she does not have yet was in the bin as well. Returns what she says ("" = none).</summary>
    string HaulBowl()
    {
        var (chance, of) = CookingData.Bin;
        var lacks = of.Where(id => Collection.Count(id) == 0 && Finds.ById(id) != null).ToList();
        if (!_cookWired || lacks.Count == 0 || _rng.Randf() >= chance) return "";
        var bowl = Finds.ById(lacks[_rng.RandiRange(0, lacks.Count - 1)])!;
        Collection.Add(bowl.Id);
        return CookLine("bin").Replace("{a}", bowl.A).Replace("{name}", bowl.Name);
    }

    /// <summary>Debug: a soup and a bowl of hers to eat it from.</summary>
    public string DebugSoup()
    {
        if (Borrow("bowl") == null) Collection.Add(CookingData.Borrow["bowl"][0].Id);
        return DebugStash("tomato_soup");
    }

    /// <summary>Debug: she eats a soup now; one is given to her first.</summary>
    public string DebugEatSoup()
    {
        DebugSoup();
        return Snack(FoodData.ById("tomato_soup")) ? $"soup out of: {Finds.ById(LastBorrowed)?.Name}" : "she has to be sitting (body: Sit down)";
    }

    /// <summary>Debug: a dish without a pan, with this very stick, bowl or blade (given to her if she lacks it), and if asked with its mishap.</summary>
    public string DebugCamp(string recipe, string with = "", bool mishap = false)
    {
        if (with.Length > 0 && Collection.Count(with) == 0) Collection.Add(with);
        if (mishap && Collection.Count(CookingData.Dud.Id) == 0) Collection.Add(CookingData.Dud.Id);
        (_nextBorrow, _nextMishap) = (with, mishap);
        var said = DebugCook(recipe);
        (_nextBorrow, _nextMishap) = ("", false);
        return said;
    }
}
