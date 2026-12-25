using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>What she cooks with and what she can make of it (assets/data/cooking.json, which explains the numbers).</summary>
public sealed class CookingData
{
    public const string Path = "res://assets/data/cooking.json";

    public sealed record Ingredient(string Id, string Name, string A, string About);
    /// <summary>A dish: the find she cooks it in or with, the food it becomes, and what goes in.</summary>
    public sealed record Recipe(string Id, string Tool, string Makes, IReadOnlyDictionary<string, int> Needs);

    public readonly List<Ingredient> Ingredients = new();
    public readonly List<Recipe> Recipes = new();
    public readonly Dictionary<string, string[]> Lines = new();
    public double HaulChance = 0.85, Chance = 0.08, Cooldown = 600, OnHead = 0.25, EatBelow = 0.45;
    public (int Min, int Max) HaulCount = (1, 2), Flips = (2, 4);

    public Ingredient? ById(string id) => Ingredients.FirstOrDefault(i => i.Id == id);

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
        var cook = Part("cook");
        data.Chance = Num(cook, "chance", data.Chance);
        data.Cooldown = Num(cook, "cooldown", data.Cooldown);
        data.Flips = Range(cook, "flips", data.Flips);
        data.OnHead = Num(cook, "on_head", data.OnHead);
        data.EatBelow = Num(cook, "eat_below", data.EatBelow);
        foreach (var v in d.ContainsKey("ingredients") ? d["ingredients"].AsGodotArray() : new Godot.Collections.Array())
        {
            var i = v.AsGodotDictionary();
            data.Ingredients.Add(new Ingredient(i["id"].AsString(), i["name"].AsString(), i["a"].AsString(), i.ContainsKey("about") ? i["about"].AsString() : ""));
        }
        foreach (var v in d.ContainsKey("recipes") ? d["recipes"].AsGodotArray() : new Godot.Collections.Array())
        {
            var r = v.AsGodotDictionary();
            data.Recipes.Add(new Recipe(r["id"].AsString(), r["tool"].AsString(), r["makes"].AsString(),
                r["needs"].AsGodotDictionary().ToDictionary(n => n.Key.AsString(), n => (int)n.Value.AsDouble())));
        }
        foreach (var (k, v) in Part("say")) data.Lines[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        return data;
    }
}
