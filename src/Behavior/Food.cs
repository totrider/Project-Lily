using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Behavior;

/// <summary>The food there is and its numbers (assets/data/food.json, which explains them).</summary>
public sealed class FoodData
{
    public const string Path = "res://assets/data/food.json";

    public sealed record Food(string Id, string Name, string Size, double Weight, double Gull, double Energy, string About);

    /// <summary>What a dish she cooked does for her: <paramref name="Factors"/> multiply what they are named after (food.json explains
    /// the names), <paramref name="Room"/> is added to her energy bar, <paramref name="Fill"/> = and it is filled at once. A snack gives <paramref name="Uses"/>, each spent by <paramref name="SpentBy"/>.</summary>
    public sealed record Buff(string Id, string Name, string Does, string[] Dishes, IReadOnlyDictionary<string, double> Factors, double Room, bool Fill, bool Flame,
        int Uses, string SpentBy, string One, string Many, string[] Say, string[] Over)
    {
        public string Count(int uses) => $"{uses} {(uses == 1 ? One : Many)}";
        public string Left(int uses) => $"{Count(uses)} left";
    }

    public readonly List<Food> All = new();
    public readonly List<Buff> Buffs = new();
    /// <summary>How many snacks' worth of one buff she can have in her at once.</summary>
    public double BuffMost = 4;
    readonly Dictionary<string, double> _portions = new();
    public int MostUses(Buff buff) => (int)Math.Round(buff.Uses * BuffMost);
    /// <summary>The uses a dish gives: a feast more than a nibble. 0 if it has no buff.</summary>
    public int UsesFrom(Food food) => BuffOf(food.Id) is { } b ? Math.Max(1, (int)Math.Ceiling(b.Uses * _portions.GetValueOrDefault(food.Size, 1))) : 0;
    /// <summary>The chance that she says so when one is used up.</summary>
    public double BuffOverChance = 0.5;
    public Buff? BuffOf(string food) => Buffs.FirstOrDefault(b => b.Dishes.Contains(food));
    public readonly Dictionary<string, string[]> Lines = new();
    public double DiveChance = 0.03, DiveCooldown = 900, DiveEmpty = 0.2;
    public double GullPatience = 1.8;
    public string GullBonus = "grey_feather";
    /// <summary>The golden seagull, which now and then comes in the ordinary one's place (food.json, gull.golden).</summary>
    public GoldenGull Golden = new();
    public sealed record GoldenGull
    {
        public double Chance { get; set; } = 0.05;
        public (int Least, int Most) Coins { get; init; } = (400, 600);
        public double Bonus { get; set; } = 0.5;
        public double FindShare { get; set; } = 0.35;
        public string FindRarity { get; init; } = "rare";
        public string[] Ingredients { get; init; } = System.Array.Empty<string>();
        public string Keepsake { get; init; } = "";
    }
    /// <summary>The fortune cookie: an extra from a dive, and what may be written in it.</summary>
    public const string Cookie = "fortune_cookie";
    public double CookieChance = 0.08, CookieCrack = 0.3;
    public string[] Fortunes = System.Array.Empty<string>();
    public double SnackRested = 0.05, SnackWornOut = 0.5, SnackAfterMin = 2, SnackAfterMax = 6;

    /// <summary>With this much energy or more she does not snack at all (a fortune cookie is curiosity, not hunger).</summary>
    public double SnackHungryBelow = 0.5;
    /// <summary>The chance that she takes something from her stash as she sits down.</summary>
    public double SnackChance(double energy) => energy >= SnackHungryBelow ? 0
        : Mathf.Lerp(SnackWornOut, SnackRested, Math.Clamp(energy / Math.Max(0.01, SnackHungryBelow), 0, 1));

    public Food? ById(string id) => All.FirstOrDefault(f => f.Id == id);

    public static FoodData Load(string path = Path)
    {
        var data = new FoodData();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return data; }
        var d = parsed.AsGodotDictionary();
        double Num(Godot.Collections.Dictionary from, string key, double fallback) => from.ContainsKey(key) ? from[key].AsDouble() : fallback;
        Godot.Collections.Dictionary Part(string key) => d.ContainsKey(key) ? d[key].AsGodotDictionary() : new Godot.Collections.Dictionary();
        var dive = Part("dive");
        data.DiveChance = Num(dive, "chance", data.DiveChance);
        data.DiveCooldown = Num(dive, "cooldown", data.DiveCooldown);
        data.DiveEmpty = Num(dive, "empty", data.DiveEmpty);
        var gull = Part("gull");
        var gullChance = Num(gull, "chance", 0.25);
        data.GullPatience = Num(gull, "patience", data.GullPatience);
        if (gull.ContainsKey("bonus")) data.GullBonus = gull["bonus"].AsString();
        if (gull.ContainsKey("golden"))
        {
            var g = gull["golden"].AsGodotDictionary();
            var coins = g["coins"].AsGodotArray();
            data.Golden = new GoldenGull
            {
                Chance = Num(g, "chance", 0.05), Coins = ((int)coins[0].AsDouble(), (int)coins[1].AsDouble()),
                Bonus = Num(g, "bonus", 0.5), FindShare = Num(g, "find_share", 0.35), FindRarity = g["find_rarity"].AsString(),
                Ingredients = g["ingredients"].AsGodotArray().Select(x => x.AsString()).ToArray(), Keepsake = g["keepsake"].AsString(),
            };
        }
        var snack = Part("snack");
        data.SnackRested = Num(snack, "rested", data.SnackRested);
        data.SnackWornOut = Num(snack, "worn_out", data.SnackWornOut);
        data.SnackHungryBelow = Num(snack, "hungry_below", data.SnackHungryBelow);
        if (snack.ContainsKey("after"))
        {
            var after = snack["after"].AsGodotArray();
            (data.SnackAfterMin, data.SnackAfterMax) = (after[0].AsDouble(), after[1].AsDouble());
        }
        var cookie = Part("cookie");
        data.CookieChance = Num(cookie, "chance", data.CookieChance);
        data.CookieCrack = Num(cookie, "crack", data.CookieCrack);
        if (cookie.ContainsKey("fortunes")) data.Fortunes = cookie["fortunes"].AsGodotArray().Select(x => x.AsString()).ToArray();
        var sizes = Part("sizes");
        foreach (var v in d.ContainsKey("foods") ? d["foods"].AsGodotArray() : new Godot.Collections.Array())
        {
            var f = v.AsGodotDictionary();
            var size = f["size"].AsString();
            data.All.Add(new Food(f["id"].AsString(), f["name"].AsString(), size, Num(f, "weight", 1), Num(f, "gull", gullChance),
                Num(sizes, size, 0.3), f.ContainsKey("about") ? f["about"].AsString() : ""));
        }
        var buffs = Part("buffs");
        data.BuffMost = Num(buffs, "most", data.BuffMost);
        if (buffs.ContainsKey("portions"))
            foreach (var (k, v) in buffs["portions"].AsGodotDictionary()) data._portions[k.AsString()] = v.AsDouble();
        data.BuffOverChance = Num(buffs, "over_chance", data.BuffOverChance);
        foreach (var v in buffs.ContainsKey("kinds") ? buffs["kinds"].AsGodotArray() : new Godot.Collections.Array())
        {
            var b = v.AsGodotDictionary();
            string[] Words(string key) => b.ContainsKey(key) ? b[key].AsGodotArray().Select(x => x.AsString()).ToArray() : System.Array.Empty<string>();
            data.Buffs.Add(new Buff(b["id"].AsString(), b["name"].AsString(), b["does"].AsString(), Words("dishes"),
                b["factors"].AsGodotDictionary().ToDictionary(f => f.Key.AsString(), f => f.Value.AsDouble()), Num(b, "room", 0), b.ContainsKey("fill") && b["fill"].AsBool(),
                b.ContainsKey("flame") && b["flame"].AsBool(), (int)Num(b, "uses", 1), b["spent_by"].AsString(), Words("left")[0], Words("left")[1], Words("say"), Words("over")));
        }
        foreach (var (k, v) in Part("say")) data.Lines[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        return data;
    }
}

/// <summary>Her stash of food and how much she has eaten of each, saved in her user data folder. Kept apart from her finds:
/// the magpie never takes food, and the gull never takes finds.</summary>
public sealed class Pantry
{
    readonly string _path;
    readonly Dictionary<string, int> _stash = new(), _eaten = new(), _larder = new(), _caught = new(), _uses = new();
    readonly List<string> _lately = new();
    const int Remembers = 6;

    public Pantry(string path = "user://pantry.json")
    {
        _path = path;
        if (!FileAccess.FileExists(path)) return;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) return;
        var d = parsed.AsGodotDictionary();
        foreach (var (key, into) in new[] { ("stash", _stash), ("eaten", _eaten), ("larder", _larder), ("caught", _caught), ("buffs", _uses) })
            if (d.ContainsKey(key))
                foreach (var (k, v) in d[key].AsGodotDictionary()) into[k.AsString()] = (int)v.AsDouble();
        if (d.ContainsKey("lately")) _lately.AddRange(d["lately"].AsGodotArray().Select(x => x.AsString()));
        // earlier fishing builds kept "raw fish", then each species, then fresh- and saltwater fillets
        foreach (var (was, now) in new[] { ("fish", "lake"), ("fish_minnow", "river"), ("fish_perch", "lake"), ("fish_catfish", "swamp"),
                     ("fish_pufferfish", "ocean"), ("fillet_fresh", "lake"), ("fillet_salt", "ocean") })
            if (_larder.Remove(was, out var old)) _larder[FishingData.Fillet(now)] = Stock(FishingData.Fillet(now)) + old;
        foreach (var (was, now) in new[] { ("catfish_stew", "fish_stew"), ("puffer_surprise", "sea_surprise") })
            if (_stash.Remove(was, out var made)) _stash[now] = Count(now) + made;
    }

    public int Count(string id) => _stash.GetValueOrDefault(id);
    public int Eaten(string id) => _eaten.GetValueOrDefault(id);
    public int Total => _stash.Values.Sum();

    public void Add(string id) { _stash[id] = Count(id) + 1; Save(); }

    /// <summary>Ingredients to cook with (cooking.json): kept apart from the food she can eat as it is.</summary>
    public int Stock(string id) => _larder.GetValueOrDefault(id);
    public int Stocked => _larder.Values.Sum();
    public void AddStock(string id) { _larder[id] = Stock(id) + 1; Save(); }

    /// <summary>One of an ingredient is gone; false if she has none.</summary>
    public bool TakeStock(string id)
    {
        if (Stock(id) <= 0) return false;
        _larder[id]--;
        Save();
        return true;
    }

    /// <summary>How many of a kind of fish she has ever caught (fishing.json).</summary>
    public int Caught(string id) => _caught.GetValueOrDefault(id);
    /// <summary>A bird she has got the better of, counted beside the fish; false if it is the first of its kind.</summary>
    public bool Met(string id)
    {
        _caught[id] = Caught(id) + 1;
        Save();
        return _caught[id] > 1;
    }
    /// <summary>A fish out of the water: counted, and if she keeps it, it goes into the larder as a fillet of its water.</summary>
    public void Catch(string id, int meat, string water)
    {
        _caught[id] = Caught(id) + 1;
        if (meat > 0) _larder[FishingData.Fillet(water)] = Stock(FishingData.Fillet(water)) + meat;
        Save();
    }

    public bool Has(IReadOnlyDictionary<string, int> needs) => needs.All(n => Stock(n.Key) >= n.Value);

    /// <summary>Uses up a recipe's ingredients and puts what they make into the stash; false (nothing changes) if any are lacking.</summary>
    public bool Cook(IReadOnlyDictionary<string, int> needs, string makes)
    {
        if (!Has(needs)) return false;
        foreach (var (id, n) in needs) _larder[id] -= n;
        Add(makes);
        return true;
    }

    /// <summary>Uses left of a buff her cooking gave her (food.json, buffs).</summary>
    public int Uses(string buff) => _uses.GetValueOrDefault(buff);
    public void SetUses(string buff, int uses)
    {
        if (Uses(buff) == uses) return;
        _uses[buff] = Math.Max(0, uses);
        Save();
    }

    /// <summary>What she had for her last few meals, the newest first.</summary>
    public IReadOnlyList<string> Lately => _lately;
    public void Remember(string id)
    {
        _lately.Insert(0, id);
        if (_lately.Count > Remembers) _lately.RemoveRange(Remembers, _lately.Count - Remembers);
        Save();
    }

    /// <summary>One of them is eaten; false if she has none.</summary>
    public bool Eat(string id)
    {
        if (Count(id) <= 0) return false;
        _stash[id]--;
        _eaten[id] = Eaten(id) + 1;
        Save();
        return true;
    }

    /// <summary>Empties it and deletes the file.</summary>
    public void Clear()
    {
        _stash.Clear();
        _eaten.Clear();
        _larder.Clear();
        _caught.Clear();
        _uses.Clear();
        _lately.Clear();
        if (FileAccess.FileExists(_path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(_path));
    }

    void Save()
    {
        Godot.Collections.Dictionary Of(Dictionary<string, int> counts)
        {
            var d = new Godot.Collections.Dictionary();
            foreach (var (k, v) in counts.Where(c => c.Value > 0).OrderBy(c => c.Key)) d[k] = v;
            return d;
        }
        using var f = FileAccess.Open(_path, FileAccess.ModeFlags.Write);
        f?.StoreString(Json.Stringify(new Godot.Collections.Dictionary { ["stash"] = Of(_stash), ["eaten"] = Of(_eaten), ["larder"] = Of(_larder), ["caught"] = Of(_caught),
            ["buffs"] = Of(_uses), ["lately"] = new Godot.Collections.Array(_lately.Select(x => (Variant)x)) }, "  "));
    }
}
