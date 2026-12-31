using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>What bites and how often (assets/data/fishing.json, which explains the numbers).</summary>
public sealed class FishingData
{
    public const string Path = "res://assets/data/fishing.json";
    /// <summary>The find she needs (finds.json).</summary>
    public const string Rod = "fishing_rod";
    /// <summary>The larder ingredient the fish of a water become (cooking.json).</summary>
    public static string Fillet(string water) => $"fillet_{water}";

    public sealed record Gift(string[] From, string AtLeast, double Luck);
    public sealed record Fish(string Id, string Name, string Rarity, int Meat, string[] Say, Gift? Thanks = null, string Water = "river", bool Upright = false);
    /// <summary>What may hang on the hook instead of a fish: the chance per bite, and which things.</summary>
    public sealed record Drop(double Chance, string[] Of);
    /// <summary>
    /// A body of water: how often the pond is one, and what she says on setting up there. <see cref="Finds"/> = old bones and
    /// the like that come up there (finds.json), <see cref="Larder"/> = ingredients (cooking.json).
    /// </summary>
    public sealed record Water(string Id, string Name, double Weight, string[] Say, Body.FishSplash.Style? Splash = null, Drop? Finds = null, Drop? Larder = null)
    {
        public bool Drops(string id) => Finds?.Of.Contains(id) == true || Larder?.Of.Contains(id) == true;
    }

    /// <summary>
    /// A chest that may hang on the hook at any water: a loot box with a look, a rarity and things of its own. Likelier at the waters it
    /// <see cref="Likes"/>. <see cref="Curse"/> = the trouble it makes before it opens ("sorrow", "rage", "tipsy"; BodyController.Chest.cs), "" = none.
    /// </summary>
    public sealed record Chest(string Id, string Name, string A, string Rarity, string[] Categories, string[] Likes, string[] Say, string Curse)
    {
        public string Picture => "seachest_" + Id;
    }

    public readonly List<Chest> Chests = new();
    public double ChestChance = 0.07, ChestLuck = 2, ChestLiking = 4;
    public readonly Dictionary<string, double> CurseSeconds = new();
    public Chest? ChestById(string id) => Chests.FirstOrDefault(c => c.Id == id || c.Picture == id);

    public readonly List<Fish> Kinds = new();
    public readonly List<Water> Waters = new();
    public readonly Dictionary<string, string[]> Lines = new();
    public string[] JunkFinds = System.Array.Empty<string>();
    public double Chance = 0.04, Cooldown = 900, Window = 2.5, Luck = 3, Slip = 0.35, Junk = 0.12;
    public (int Min, int Max) Casts = (1, 3);
    public (double Min, double Max) Wait = (5, 18);

    public Fish? ById(string id) => Kinds.FirstOrDefault(f => f.Id == id);

    public static FishingData Load(string path = Path)
    {
        var data = new FishingData();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return data; }
        var d = parsed.AsGodotDictionary();
        Godot.Collections.Dictionary Part(string key) => d.ContainsKey(key) ? d[key].AsGodotDictionary() : new Godot.Collections.Dictionary();
        static double Num(Godot.Collections.Dictionary from, string key, double fallback) => from.ContainsKey(key) ? from[key].AsDouble() : fallback;
        static string[] Strings(Variant v) => v.AsGodotArray().Select(x => x.AsString()).ToArray();
        static Drop? Drops(Godot.Collections.Dictionary row, string key) =>
            row.ContainsKey(key) && row[key].AsGodotDictionary() is { } x ? new Drop(Num(x, "chance", 0.1), Strings(x["of"])) : null;
        var fish = Part("fish");
        data.Chance = Num(fish, "chance", data.Chance);
        data.Cooldown = Num(fish, "cooldown", data.Cooldown);
        data.Window = Num(fish, "window", data.Window);
        data.Luck = Num(fish, "luck", data.Luck);
        data.Slip = Num(fish, "slip", data.Slip);
        data.Junk = Num(fish, "junk", data.Junk);
        if (fish.ContainsKey("casts") && fish["casts"].AsGodotArray() is { Count: 2 } times) data.Casts = ((int)times[0].AsDouble(), (int)times[1].AsDouble());
        if (fish.ContainsKey("wait") && fish["wait"].AsGodotArray() is { Count: 2 } w) data.Wait = (w[0].AsDouble(), w[1].AsDouble());
        if (d.ContainsKey("junk_finds")) data.JunkFinds = Strings(d["junk_finds"]);
        foreach (var v in d.ContainsKey("kinds") ? d["kinds"].AsGodotArray() : new Godot.Collections.Array())
        {
            var f = v.AsGodotDictionary();
            Gift? gift = null;
            if (f.ContainsKey("gift") && f["gift"].AsGodotDictionary() is { } g)
                gift = new Gift(Strings(g["from"]), g["at_least"].AsString(), Num(g, "luck", 1));
            data.Kinds.Add(new Fish(f["id"].AsString(), f["name"].AsString(), f["rarity"].AsString(), (int)Num(f, "meat", 1), Strings(f["say"]), gift, f["water"].AsString(), f.ContainsKey("upright") && f["upright"].AsBool()));
        }
        foreach (var v in d.ContainsKey("waters") ? d["waters"].AsGodotArray() : new Godot.Collections.Array())
        {
            var row = v.AsGodotDictionary();
            Body.FishSplash.Style? splash = null;
            if (row.ContainsKey("splash") && row["splash"].AsGodotDictionary() is { } look && Strings(look["tones"]) is { Length: 3 } tones)
                splash = new Body.FishSplash.Style(look["kind"].AsString(), tones.Select(t => new Color(t)).ToArray());
            data.Waters.Add(new Water(row["id"].AsString(), row["name"].AsString(), Num(row, "weight", 1), Strings(row["say"]), splash, Drops(row, "finds"), Drops(row, "larder")));
        }
        var chests = Part("chests");
        data.ChestChance = Num(chests, "chance", data.ChestChance);
        data.ChestLuck = Num(chests, "luck", data.ChestLuck);
        data.ChestLiking = Num(chests, "liking", data.ChestLiking);
        if (chests.ContainsKey("seconds")) foreach (var (k, v) in chests["seconds"].AsGodotDictionary()) data.CurseSeconds[k.AsString()] = v.AsDouble();
        foreach (var v in chests.ContainsKey("kinds") ? chests["kinds"].AsGodotArray() : new Godot.Collections.Array())
        {
            var c = v.AsGodotDictionary();
            data.Chests.Add(new Chest(c["id"].AsString(), c["name"].AsString(), c.ContainsKey("a") ? c["a"].AsString() : "a", c["rarity"].AsString(), Strings(c["of"]),
                c.ContainsKey("likes") ? Strings(c["likes"]) : System.Array.Empty<string>(), Strings(c["say"]), c.ContainsKey("curse") ? c["curse"].AsString() : ""));
        }
        foreach (var (k, v) in Part("say")) data.Lines[k.AsString()] = Strings(v);
        return data;
    }
}
