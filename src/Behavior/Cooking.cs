using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>What she cooks with and what she can make of it (assets/data/cooking.json, which explains the numbers).</summary>
public sealed class CookingData
{
    public const string Path = "res://assets/data/cooking.json";

    public sealed record Ingredient(string Id, string Name, string A, string About, bool Haul = true);
    /// <summary>A dish: the find she cooks it in or with, the food it becomes, and what goes in.</summary>
    public sealed record Recipe(string Id, string Tool, string Makes, IReadOnlyDictionary<string, int> Needs,
        string Pan = "cake", (int Min, int Max)? Flips = null, IReadOnlyDictionary<string, string[]>? Say = null, bool Fiery = false,
        string With = "", string Unless = "", (double Chance, string Makes)? Burnt = null, string Better = "", string Moves = "")
    {
        /// <summary>Is this one of the finds she makes it in?</summary>
        public bool MadeWith(string find) => find == Tool || find == Better;
    }
    // With = made with something she only borrows, instead of a tool (a kind in Borrow); Unless = not while she has one of that
    // Moves = how it moves in the pan: "" = flipped whole like a pancake, "toss" = loose bits that rain back in, "turn" = it lies and
    // sizzles and is turned over, "shake" = rolled about by shaking the pan (BodyController.PanMoves.cs).
    // kind; Better = what she makes it in instead once she has that (soup in the copper pot); Burnt = the chance that it burns, and the food it is then.
    /// <summary>A find that will do as a stick, bowl or knife; Say = her lines about serving in it.</summary>
    public sealed record Borrowed(string Id, double Weight, string[] Say, bool Show = false);      // Show = a sword far too long for it: one draw (BodyController.SushiShow.cs)
    public readonly Dictionary<string, Borrowed[]> Borrow = new();
    /// <summary>The blade that only squashes a roll, and the chance that she tries it first.</summary>
    public (string Id, double Chance) Dud = ("", 0);
    /// <summary>Bowls that turn up in a dumpster while she has none like them.</summary>
    public (double Chance, string[] Of) Bin = (0, Array.Empty<string>());
    /// <summary>The tool drinks are made with: she shakes and pours instead of cooking.</summary>
    public const string Jug = "jug";
    /// <summary>What soups, stews and porridges are stirred in, once she has forged it.</summary>
    public const string Pot = "copper_pot";
    /// <summary>The dragon oven she bakes in, and the heart waffle iron.</summary>
    public const string Oven = "clay_oven", Iron = "waffle_iron";
    /// <summary>A need that any one of several ingredients meets ("any fish").</summary>
    public sealed record Group(string Name, string[] Of);

    public readonly List<Ingredient> Ingredients = new();
    public readonly List<Recipe> Recipes = new();
    public readonly Dictionary<string, Group> Groups = new();
    public readonly Dictionary<string, string[]> Lines = new();
    public double HaulChance = 0.85, Chance = 0.08, Cooldown = 600, OnHead = 0.25, EatBelow = 0.45;
    public (int Min, int Max) HaulCount = (1, 2), Flips = (2, 4);
    /// <summary>Acorns (Brain.Acorns.cs): the chance that one lies buried where she digs, that a trip brings some home, and how many then.</summary>
    public double AcornDig = 0.08, AcornTrip = 0.35;
    public (int Min, int Max) AcornCount = (1, 3);

    public Ingredient? ById(string id) => Ingredients.FirstOrDefault(i => i.Id == id);
    public string NameOf(string need) => Groups.TryGetValue(need, out var g) ? g.Name : ById(need)?.Name ?? need;
    /// <summary>Is this ingredient one a recipe's needs can use?</summary>
    public bool Uses(Recipe recipe, string ingredient) =>
        recipe.Needs.Keys.Any(k => k == ingredient || Groups.TryGetValue(k, out var g) && g.Of.Contains(ingredient));
    /// <summary>How much she has toward a need (a group: all its kinds together).</summary>
    public int Have(string need, Func<string, int> stock) => Groups.TryGetValue(need, out var g) ? g.Of.Sum(stock) : stock(need);

    /// <summary>The ingredients a recipe would really use up: named ones first, then each of a group from the kind she has
    /// most of. Null = she has not enough.</summary>
    public Dictionary<string, int>? Resolve(Recipe recipe, Func<string, int> stock)
    {
        var used = new Dictionary<string, int>();
        foreach (var (need, n) in recipe.Needs.OrderBy(x => Groups.ContainsKey(x.Key)))
            for (var i = 0; i < n; i++)
            {
                var kinds = Groups.TryGetValue(need, out var g) ? g.Of : new[] { need };
                var pick = kinds.OrderByDescending(k => stock(k) - used.GetValueOrDefault(k)).First();
                if (stock(pick) - used.GetValueOrDefault(pick) <= 0) return null;
                used[pick] = used.GetValueOrDefault(pick) + 1;
            }
        return used;
    }

    public static CookingData Load(string path = Path)
    {
        var data = new CookingData();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return data; }
        var d = parsed.AsGodotDictionary();
        Godot.Collections.Dictionary Part(string key) => d.ContainsKey(key) ? d[key].AsGodotDictionary() : new Godot.Collections.Dictionary();
        static double Num(Godot.Collections.Dictionary from, string key, double fallback) => from.ContainsKey(key) ? from[key].AsDouble() : fallback;
        static (int, int) Range(Godot.Collections.Dictionary from, string key, (int, int) fallback)
        {
            if (!from.ContainsKey(key)) return fallback;
            var a = from[key].AsGodotArray();
            return ((int)a[0].AsDouble(), (int)a[1].AsDouble());
        }
        var haul = Part("haul");
        data.HaulChance = Num(haul, "chance", data.HaulChance);
        data.HaulCount = Range(haul, "count", data.HaulCount);
        var acorns = Part("acorns");
        data.AcornDig = Num(acorns, "dig", data.AcornDig);
        data.AcornTrip = Num(acorns, "trip", data.AcornTrip);
        data.AcornCount = Range(acorns, "count", data.AcornCount);
        var cook = Part("cook");
        data.Chance = Num(cook, "chance", data.Chance);
        data.Cooldown = Num(cook, "cooldown", data.Cooldown);
        data.Flips = Range(cook, "flips", data.Flips);
        data.OnHead = Num(cook, "on_head", data.OnHead);
        data.EatBelow = Num(cook, "eat_below", data.EatBelow);
        foreach (var (k, v) in Part("borrow"))
        {
            if (k.AsString().StartsWith("_")) continue;
            var of = v.AsGodotDictionary();
            if (k.AsString() == "dud") data.Dud = (of["id"].AsString(), Num(of, "chance", 0));
            else if (k.AsString() == "bin") data.Bin = (Num(of, "chance", 0), of["of"].AsGodotArray().Select(x => x.AsString()).ToArray());
            else data.Borrow[k.AsString()] = of.Select(b =>
            {
                var how = b.Value.AsGodotDictionary();
                return new Borrowed(b.Key.AsString(), Num(how, "weight", 1), how.ContainsKey("say") ? how["say"].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>(), how.ContainsKey("show") && how["show"].AsBool());
            }).ToArray();
        }
        foreach (var v in d.ContainsKey("ingredients") ? d["ingredients"].AsGodotArray() : new Godot.Collections.Array())
        {
            var i = v.AsGodotDictionary();
            data.Ingredients.Add(new Ingredient(i["id"].AsString(), i["name"].AsString(), i["a"].AsString(), i.ContainsKey("about") ? i["about"].AsString() : "",
                !i.ContainsKey("haul") || i["haul"].AsBool()));
        }
        foreach (var (k, v) in Part("groups"))
        {
            var g = v.AsGodotDictionary();
            data.Groups[k.AsString()] = new Group(g["name"].AsString(), g["of"].AsGodotArray().Select(x => x.AsString()).ToArray());
        }
        foreach (var v in d.ContainsKey("recipes") ? d["recipes"].AsGodotArray() : new Godot.Collections.Array())
        {
            var r = v.AsGodotDictionary();
            data.Recipes.Add(new Recipe(r["id"].AsString(), r.ContainsKey("tool") ? r["tool"].AsString() : "", r["makes"].AsString(),
                r["needs"].AsGodotDictionary().ToDictionary(n => n.Key.AsString(), n => (int)n.Value.AsDouble()),
                r.ContainsKey("pan") ? r["pan"].AsString() : "cake",
                r.ContainsKey("flips") ? Range(r, "flips", data.Flips) : null,
                r.ContainsKey("say") ? r["say"].AsGodotDictionary().ToDictionary(s => s.Key.AsString(), s => s.Value.AsGodotArray().Select(x => x.AsString()).ToArray()) : null,
                r.ContainsKey("fiery") && r["fiery"].AsBool(),
                r.ContainsKey("with") ? r["with"].AsString() : "", r.ContainsKey("unless") ? r["unless"].AsString() : "",
                r.ContainsKey("burnt") ? (Num(r["burnt"].AsGodotDictionary(), "chance", 0), r["burnt"].AsGodotDictionary()["makes"].AsString()) : null,
                r.ContainsKey("pot") && r["pot"].AsBool() ? Pot : r.ContainsKey("better") ? r["better"].AsString() : "",
                r.ContainsKey("moves") ? r["moves"].AsString() : ""));
        }
        foreach (var (k, v) in Part("say")) data.Lines[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        return data;
    }
}
