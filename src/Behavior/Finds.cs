using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// What she can dig up, from assets/data/finds.json. Every find has a category (crystals and gems, treasure, fossils, keepsakes,
/// junk) and a rarity (common to legendary). A dig first draws the rarity, then a category that has something of that rarity,
/// then the find. The rarity also says how excited she is about it; junk is thrown away whatever its rarity.
/// </summary>
public sealed partial class Finds
{
    public const string Path = "res://assets/data/finds.json";

    /// <summary>
    /// One find. With <see cref="Trivia"/> she names it and tells one fact (in turn, one per find); otherwise she says one of
    /// <see cref="Say"/>. Rarity = the index into <see cref="Rarities"/>. Appeal = the chance that she keeps it (1 = always;
    /// see <see cref="KeepChance"/>). Great = a weapon of the great size class. Spar / SparAfter = a weapon's own lines for practising with it (Hit / Miss: for landing and missing, else the class's). Junk = from a junk category. Kept / Tossed = its own lines for her verdict.
    /// </summary>
    public sealed record Find(string Id, string Name, string A, string Category, int Rarity, double Appeal, bool Junk, double Weight, string[] Trivia, string[] Say,
        string[] Kept, string[] Tossed, IReadOnlyDictionary<string, int>? Recipe = null, bool Made = false, bool Great = false,
        string[]? Spar = null, string[]? SparAfter = null, int Sides = 0, string[]? Hit = null, string[]? Miss = null, string[]? Trip = null, string[]? TripAfter = null, bool Starter = false, string ListedIn = "", bool Quiet = false,
        string[]? Admire = null, string[]? Toss = null, string[]? Fetched = null, bool Gift = false, bool Sky = false, string[]? Found = null)
    {
        public bool Gem => Category == "gem";
        // Gift: never dug up, it comes from one place only: the mandrake root from its plant (Brain.Mandrake.cs), or the year's plushie, given to her in the red envelope, the other animals' sold by the shop during the festival (Brain.Shop.Lunar.cs); never dug up, though others of its category are; it counts as Made.
        // Sky: it falls from the sky (Brain.Meteor.cs), so it is in no dig, box or haul; otherwise a find like any other (the shop may have one). Found = its own words for the first of it.
        /// <summary>A joke she can only buy on a joke day: never dug up or made, and the inventory does not show it before she has seen it.</summary>
        public bool Joke => Category == "joke";
        /// <summary>The inventory tab it is listed under: its category, unless the data says otherwise (the dice are tools there, but are dug up as keepsakes).</summary>
        public string Tab => ListedIn.Length > 0 ? ListedIn : Category;
    }

    /// <summary>A rarity: its share of the digs, the colour of its effects, extra seconds she holds the find up, extra swings,
    /// how excited she gets (0-4) and what she cries out first.</summary>
    public sealed record Rarity(string Id, double Chance, Color Colour, double Hold, int Swings, int Excitement, string[] Exclaim);

    /// <summary>A category of finds and how often it comes up among the categories that have something of the rarity drawn.</summary>
    /// <summary>Made = its finds never come out of the ground, a box or the cube's exchange: she forges them (see <see cref="Forgeable"/>).</summary>
    public sealed record Category(string Id, string Name, double Weight, bool Junk, double Appeal, bool Made = false, string ListedIn = "");

    /// <summary>A game about digging: while it is in front she digs more often and some finds are likelier.</summary>
    /// <summary>A kind of loot box and the categories its contents come from.</summary>
    public sealed record Box(string Id, string Name, string A, double Weight, string[] Categories);

    public sealed record Game(string[] Match, double Boost, string[] Favours, double Luck);

    public IReadOnlyList<Find> All { get; private set; } = Array.Empty<Find>();
    public IReadOnlyList<Rarity> Rarities { get; private set; } = new[] { new Rarity("common", 1, new Color("c9c2b2"), 0, 0, 0, Array.Empty<string>()) };
    public IReadOnlyList<Category> Categories { get; private set; } = Array.Empty<Category>();
    public IReadOnlyList<Game> Games { get; private set; } = Array.Empty<Game>();

    /// <summary>The rarity of a find (its excitement is 0 for junk: she is never thrilled by a boot).</summary>
    public Rarity RarityOf(Find find) => Rarities[Math.Clamp(find.Rarity, 0, Rarities.Count - 1)];
    public int Excitement(Find find) => find.Junk ? 0 : RarityOf(find).Excitement;

    // ---- her cube: three of a kind in, one better thing out (finds.json 'cube') ----

    string[] _cubeStart = Array.Empty<string>(), _cubeOpening = Array.Empty<string>(), _cubeDone = Array.Empty<string>();

    /// <summary>How many of one find go into the cube.</summary>
    public int CubeNeeds { get; private set; } = 3;
    readonly Dictionary<string, int> _cubeKeeps = new(), _forgeKeeps = new();       // by rarity: her stockpile
    /// <summary>How many of this find she holds on to before she cubes any of it by herself (by rarity: her stockpile).</summary>
    public int CubeKeep(Find find) => _cubeKeeps.GetValueOrDefault(RarityOf(find).Id, 1);
    /// <summary>Chance per pause that she uses the cube when she can, and seconds between uses.</summary>
    public double CubeChance { get; private set; } = 0.05;
    public double CubeCooldown { get; private set; } = 400;
    /// <summary>The rarity (index) that the same junk three times over turns into.</summary>
    public int CubeJunkTo { get; private set; }

    bool IsJunk(string category) => Categories.FirstOrDefault(c => c.Id == category)?.Junk == true;

    /// <summary>Can this find go into the cube at all? Not the highest rarity: there is nothing better (junk always can).</summary>
    public bool CanCube(Find find) => !find.Made && (find.Junk || find.Rarity < Rarities.Count - 1);

    /// <summary>The finds she has enough of to cube: <see cref="CubeNeeds"/> to put in, on top of her stockpile
    /// (<see cref="CubeKeep"/>) and of what she is saving up for.</summary>
    public List<Find> Cubable(Collection has) => All.Where(x => CanCube(x) && has.Count(x.Id) >= CubeNeeds + CubeKeep(x) + Reserved(x.Id, has)).ToList();

    /// <summary>
    /// What comes out for three of <paramref name="find"/>: something one rarity up, of its own category when that has one, else
    /// of any category that is not junk; junk turns into something of the <see cref="CubeJunkTo"/> rarity that is not junk.
    /// </summary>
    public Find? CubeResult(Find find, Func<float> roll)
    {
        if (!CanCube(find)) return null;
        var want = find.Junk ? CubeJunkTo : find.Rarity + 1;
        var good = Categories.Where(c => !c.Junk && !c.Made).Select(c => c.Id).ToList();
        if (!find.Junk && All.Any(x => x.Category == find.Category && x.Rarity == want)) return Pick(roll, category: find.Category, rarity: want);
        var pool = good.Where(c => All.Any(x => x.Category == c && x.Rarity == want)).ToList();
        return pool.Count == 0 ? null : Pick(roll, rarity: want, among: pool);
    }

    static void ReadKeeps(Godot.Collections.Dictionary block, Dictionary<string, int> into)
    {
        if (block.ContainsKey("keeps"))
            foreach (var (rarity, n) in block["keeps"].AsGodotDictionary()) into[rarity.AsString()] = Math.Max(0, (int)n.AsDouble());
    }

    static string OneOf(string[] lines, Func<float> roll) => lines.Length == 0 ? "" : lines[Math.Min(lines.Length - 1, (int)(roll() * lines.Length))];
    /// <summary>Her lines around the cube: taking it out ({name}, {a} = what goes in), as it rattles, and when it is done.</summary>
    public string CubeStartLine(Find find, Func<float> roll) => OneOf(_cubeStart, roll).Replace("{name}", find.Name).Replace("{a}", find.A);
    public string CubeOpeningLine(Func<float> roll) => OneOf(_cubeOpening, roll);
    public string CubeDoneLine(Func<float> roll) => OneOf(_cubeDone, roll);

    // ---- forging: a weapon is made in the cube from a recipe of finds, once (finds.json 'forge' and each weapon's 'recipe') ----

    string[] _craftStart = Array.Empty<string>();
    string[] _forgeLast = Array.Empty<string>(), _forgeSpare = Array.Empty<string>(), _forgeStart = Array.Empty<string>(), _forgeOpening = Array.Empty<string>(), _forgeDone = Array.Empty<string>();

    /// <summary>
    /// How many of an ingredient she must have for <paramref name="goal"/> (a weapon or a cosmetic craft). What the user has
    /// marked to save up for, and a weapon that has to be made for it first, needs only the recipe and one to keep (a weapon
    /// used up in an upgrade: just the weapon).
    /// Anything else must also leave her stockpile (by rarity) and what is being saved for something else. A tool she works with
    /// (finds.json forge 'last_one') may take the last one of a thing: it is worth more to her than the spare.
    /// </summary>
    public int ForgeNeeds(string goal, Find thing, int recipe, Collection has) => recipe + (thing.Made || TakesLast(goal) && (!_forgeSpare.Contains(thing.Id) || OnTheList(goal, has)) ? 0
        : OnTheList(goal, has) || TakesLast(goal) ? 1 : Math.Max(1, _forgeKeeps.GetValueOrDefault(RarityOf(thing).Id, 1))) + (OnTheList(goal, has) ? 0 : Reserved(thing.Id, has));

    bool TakesLast(string goal) => _forgeLast.Contains(goal);

    /// <summary>What a recipe of <paramref name="find"/> still lacks, as (ingredient, how many more she needs); empty = she has it all.</summary>
    public List<(Find Thing, int More)> ForgeMissing(Find find, Collection has) => Missing(find.Id, find.Recipe, has);

    List<(Find Thing, int More)> Missing(string goal, IReadOnlyDictionary<string, int>? recipe, Collection has)
    {
        var missing = new List<(Find, int)>();
        if (recipe == null) return missing;
        foreach (var (id, n) in recipe)
            if (ById(id) is { } thing && ForgeNeeds(goal, thing, n, has) - has.Count(id) is > 0 and var more) missing.Add((thing, more));
        return missing;
    }

    /// <summary>
    /// Can she forge this now? It has a recipe, she owns none of it (a weapon used up in an upgrade can be made again), and
    /// every ingredient is there as <see cref="ForgeNeeds"/> asks.
    /// </summary>
    public bool CanForge(Find find, Collection has) =>
        find.Recipe is { Count: > 0 } && has.Count(find.Id) == 0 && find.Recipe.Keys.All(id => ById(id) != null) && ForgeMissing(find, has).Count == 0;

    /// <summary>Everything she could forge right now.</summary>
    public List<Find> Forgeable(Collection has) => All.Where(x => CanForge(x, has)).ToList();

    /// <summary>
    /// Does something she has not made yet still want more of this find than she has? Then she keeps it when she digs it up,
    /// junk included.
    /// </summary>
    public bool WantedForForge(Find find, Collection has) =>
        Reserved(find.Id, has) is > 0 and var spoken && has.Count(find.Id) <= spoken
        || All.Any(w => w.Recipe != null && has.Count(w.Id) == 0 && w.Recipe.TryGetValue(find.Id, out var n) && has.Count(find.Id) < ForgeNeeds(w.Id, find, n, has))
        || Cosmetics.Any(c => c.Recipe != null && !has.HasPerk(c.Id) && c.Recipe.TryGetValue(find.Id, out var n) && has.Count(find.Id) < n + 1);

    // ---- cosmetics she earns (finds.json 'cosmetics'): crafted from a recipe on the user's say, or given by a wish ----

    /// <summary>A thing to wear that has to be earned. Id = its perk; Slot: only one of a slot is worn; Recipe null = not crafted
    /// (<see cref="How"/> says how it is got); Say = her line when it is made. Twin = the same thing for another slot (a pick for the other side of
    /// the pickaxe): made once, she has both.</summary>
    public sealed record Cosmetic(string Id, string Name, string About, string Slot, int Rarity, IReadOnlyDictionary<string, int>? Recipe, string How, string Say, string Skill = "", int Level = 0, string With = "", string Twin = "");

    public IReadOnlyList<Cosmetic> Cosmetics { get; private set; } = Array.Empty<Cosmetic>();
    public Cosmetic? CosmeticById(string id) => Cosmetics.FirstOrDefault(c => c.Id == id);

    /// <summary>The slot of a craft that is a piece of clothing (items.json has the same id and says where it sits).</summary>
    public const string ClothesSlot = "clothes";

    /// <summary>For the self-test: a craft the data does not have (null recipe list = take it away again).</summary>
    internal void SetTestCosmetic(string id, Cosmetic? craft) =>
        Cosmetics = Cosmetics.Where(c => c.Id != id).Concat(craft == null ? Array.Empty<Cosmetic>() : new[] { craft }).ToArray();

    /// <summary>What a cosmetic craft still lacks; the user asks for it, so her stockpile is not held back (one of each is).</summary>
    public List<(Find Thing, int More)> CraftMissing(Cosmetic c, Collection has)
    {
        var missing = new List<(Find, int)>();
        foreach (var (id, n) in c.Recipe ?? new Dictionary<string, int>())
            if (ById(id) is { } thing && n + (thing.Made ? 0 : 1) - has.Count(id) is > 0 and var more) missing.Add((thing, more));
        return missing;
    }

    /// <summary>Her lines around forging: taking the cube out ({name}, {a} = the weapon), as it rattles, and when it is done.</summary>
    public string ForgeStartLine(Find find, Func<float> roll) => OneOf(_forgeStart, roll).Replace("{name}", find.Name).Replace("{a}", find.A);
    public string CraftStartLine(Cosmetic c, Func<float> roll) => OneOf(_craftStart, roll).Replace("{name}", c.Name);
    public string ForgeOpeningLine(Func<float> roll) => OneOf(_forgeOpening, roll);
    public string ForgeDoneLine(Func<float> roll) => OneOf(_forgeDone, roll);

    // ---- practice with a weapon she made (finds.json 'wield') ----

    readonly Dictionary<string, string[]> _wieldLines = new(), _wieldAfter = new();

    /// <summary>Chance per pause on the ground that she takes a weapon out, and seconds between.</summary>
    public double WieldChance { get; private set; } = 0.05;
    public double WieldCooldown { get; private set; } = 360;
    /// <summary>How often she takes a shield along on her other arm, when she has one and the weapon leaves that hand free.</summary>
    public double ShieldChance { get; private set; } = 0.4;

    /// <summary>What she says with a weapon in her hands, and after she has put it away: the weapon's own lines (about where
    /// it comes from) when it has them, else those of its class ("one", "two", "great"; {name}, {a}).</summary>
    public string WieldLine(Find find, string cls, Func<float> roll) => WieldOneOf(find.Spar, _wieldLines, find, cls, roll);
    public string WieldAfterLine(Find find, string cls, Func<float> roll) => WieldOneOf(find.SparAfter, _wieldAfter, find, cls, roll);

    // Sparring (Brain.Melee.cs): what she says going for the pointer, when the blade lands and when every swing missed. The first uses the
    // weapon's own lines when it has them (they are about where it comes from); the other two are by class.
    readonly Dictionary<string, string[]> _fightLines = new(), _hitLines = new(), _missLines = new(), _strayLines = new();
    public string FightLine(Find find, string cls, Func<float> roll) => WieldOneOf(find.Spar, _fightLines, find, cls, roll);
    /// <summary>The hole gun as a way to get about: what she says taking it out for a trip, and what she says when she has come out of the other hole.</summary>
    public string TripLine(Find find, Func<float> roll) => OneOf(find.Trip is { Length: > 0 } ? find.Trip : Array.Empty<string>(), roll).Replace("{name}", find.Name).Replace("{a}", find.A);
    public string TripAfterLine(Find find, Func<float> roll) => OneOf(find.TripAfter is { Length: > 0 } ? find.TripAfter : Array.Empty<string>(), roll).Replace("{name}", find.Name).Replace("{a}", find.A);
    public string HitLine(Find find, string cls, Func<float> roll) => WieldOneOf(find.Hit, _hitLines, find, cls, roll);
    public string MissLine(Find find, string cls, Func<float> roll) => WieldOneOf(find.Miss, _missLines, find, cls, roll);
    /// <summary>The pointer was in the way of her practising: what she says (by class).</summary>
    public string StrayLine(Find find, string cls, Func<float> roll) => WieldOneOf(null, _strayLines, find, cls, roll);

    string WieldOneOf(string[]? own, Dictionary<string, string[]> byClass, Find find, string cls, Func<float> roll) =>
        OneOf(own is { Length: > 0 } ? own : byClass.GetValueOrDefault(cls) ?? Array.Empty<string>(), roll).Replace("{name}", find.Name).Replace("{a}", find.A);

    // ---- her digging level: experience for every dig, levels on a curve (finds.json: rarities[].xp and 'levels') ----

    double[] _xp = { 10 };                                  // per rarity
    double[] _curve = Array.Empty<double>();                // experience needed for each level (index = level)
    string[] _levelUp = Array.Empty<string>();
    readonly SortedDictionary<int, string[]> _milestones = new();

    /// <summary>The highest level, and the experience it takes to get there (the table is the well-known one, as it is).</summary>
    public int MaxLevel { get; private set; } = 99;
    public double XpAtMax => XpFor(MaxLevel);
    /// <summary>The colour of the level-up effect.</summary>
    public Color LevelColour { get; private set; } = new("ffd75a");
    public IEnumerable<int> Milestones => _milestones.Keys;

    /// <summary>The experience a dig that brings this up is worth: by its rarity; junk counts as the lowest.</summary>
    public double XpOf(Find find) => XpOf(find, false);

    /// <summary>
    /// The same, for the dig itself: the find's own 'xp' if it has one, else its rarity's times its category's factor;
    /// <paramref name="fresh"/> = the first of its kind in her collection, worth <see cref="NewFindXp"/> times as much;
    /// and all of it grows with her <paramref name="level"/> (<see cref="LevelFactor"/>), as the table does.
    /// </summary>
    public double XpOf(Find find, bool fresh, int level = 1)
    {
        var worth = _ownXp.TryGetValue(find.Id, out var own)
            ? own
            : _xp[find.Junk ? 0 : Math.Clamp(find.Rarity, 0, _xp.Length - 1)] * _categoryXp.GetValueOrDefault(find.Category, 1);
        return Math.Max(1, Math.Round(worth * (fresh ? NewFindXp : 1) * LevelFactor(level)));
    }

    /// <summary>How many ordinary digs a level takes: <see cref="DigsFirst"/> for the first, growing evenly to <see cref="DigsLast"/> for the last.</summary>
    public double DigsFirst { get; private set; } = 8;
    public double DigsLast { get; private set; } = 250;
    public double DigsFor(int level)
    {
        level = Math.Clamp(level, 1, MaxLevel - 1);
        return MaxLevel <= 2 ? DigsFirst : DigsFirst * Math.Pow(DigsLast / DigsFirst, (level - 1) / (double)(MaxLevel - 2));
    }

    /// <summary>What an ordinary dig is worth before her level counts: the rarities' 'xp' weighed by their chances.</summary>
    public double OrdinaryXp
    {
        get
        {
            double sum = 0, share = 0;
            for (var i = 0; i < Rarities.Count && i < _xp.Length; i++) { sum += Rarities[i].Chance * _xp[i]; share += Rarities[i].Chance; }
            return share > 0 && sum > 0 ? sum / share : 10;
        }
    }

    /// <summary>
    /// The factor on every find's experience at <paramref name="level"/>: such that the level takes <see cref="DigsFor"/>
    /// ordinary digs, whatever the table asks for it.
    /// </summary>
    public double LevelFactor(int level)
    {
        level = Math.Clamp(level, 1, MaxLevel - 1);
        return (XpFor(level + 1) - XpFor(level)) / (OrdinaryXp * DigsFor(level));
    }

    readonly Dictionary<string, double> _ownXp = new();         // find id -> its own experience
    readonly Dictionary<string, double> _categoryXp = new();    // category id -> factor
    /// <summary>The factor for a new kind of find.</summary>
    public double NewFindXp { get; private set; } = 1.5;

    double[] Curve()
    {
        if (_curve.Length == MaxLevel + 1) return _curve;
        var raw = new double[MaxLevel + 1];
        double points = 0;
        for (var level = 1; level < MaxLevel; level++)
        {
            points += Math.Floor(level + 300 * Math.Pow(2, level / 7.0));
            raw[level + 1] = Math.Floor(points / 4);
        }
        return _curve = raw;                                    // the table as it is: 83 for level 2, 13,034,431 for 99
    }

    /// <summary>The experience at which <paramref name="level"/> begins (level 1 = 0).</summary>
    public double XpFor(int level) => Curve()[Math.Clamp(level, 1, MaxLevel)];

    /// <summary>The level this much experience makes (1 to <see cref="MaxLevel"/>).</summary>
    public int LevelFor(double xp)
    {
        var curve = Curve();
        var level = 1;
        while (level < MaxLevel && xp >= curve[level + 1]) level++;
        return level;
    }

    /// <summary>
    /// What she says on reaching <paramref name="to"/> from <paramref name="from"/>: the line of the highest milestone she
    /// passed on the way, else a general one. {dig_level} in it is her level.
    /// </summary>
    public string LevelLine(int from, int to, Func<float> roll)
    {
        var lines = _milestones.Where(m => m.Key > from && m.Key <= to).Select(m => m.Value).LastOrDefault() ?? _levelUp;
        return lines.Length == 0 ? "" : lines[Math.Min(lines.Length - 1, (int)(roll() * lines.Length))];
    }

    /// <summary>True if a milestone lies in (<paramref name="from"/>, <paramref name="to"/>].</summary>
    public bool PassedMilestone(int from, int to) => _milestones.Keys.Any(k => k > from && k <= to);
    /// <summary>How many times she swings before something comes up (a range).</summary>
    public (int Min, int Max) Swings { get; set; } = (3, 6);
    /// <summary>How much more often she digs while any known game is in front.</summary>
    public double GameBoost { get; private set; } = 3;
    /// <summary>How much likelier a game's favoured finds are.</summary>
    public double FavourWeight { get; private set; } = 6;

    string[] _found = Array.Empty<string>();
    string[] _again = Array.Empty<string>();
    string[] _admire = Array.Empty<string>();
    readonly Dictionary<string, string[]> _admireBy = new();   // category id -> more lines for its things
    string[] _factLead = Array.Empty<string>();
    /// <summary>Chance that, looking at a thing with facts, she tells one of them instead.</summary>
    public double AdmireFactChance { get; private set; } = 0.4;
    string[] _ponder = Array.Empty<string>();
    string[] _kept = Array.Empty<string>();
    string[] _tossed = Array.Empty<string>();
    string[] _enough = Array.Empty<string>();
    readonly Dictionary<string, double> _lean = new();

    public IReadOnlyList<Box> Boxes { get; private set; } = Array.Empty<Box>();
    /// <summary>Chance that a dig turns up a loot box instead of a find, and how many things are in one (before the rarity's extra).</summary>
    public double BoxChance { get; set; } = 0.05;
    public (int Min, int Max) BoxCount { get; private set; } = (2, 3);
    string[] _boxFound = Array.Empty<string>();
    string[] _boxOpening = Array.Empty<string>();
    string[] _boxDone = Array.Empty<string>();

    public Box? BoxById(string id) => Boxes.FirstOrDefault(b => b.Id == id);

    /// <summary>A kind of loot box, by weight.</summary>
    public Box? PickBox(Func<float> roll)
    {
        if (Boxes.Count == 0) return null;
        var at = roll() * Boxes.Sum(b => Math.Max(0.0001, b.Weight));
        foreach (var b in Boxes)
        {
            at -= Math.Max(0.0001, b.Weight);
            if (at <= 0) return b;
        }
        return Boxes[^1];
    }

    /// <summary>
    /// What is in a box of the rarity <paramref name="tier"/>: the first thing of the box's own rarity (or the nearest its
    /// categories have), the others drawn with luck 1 + tier; one thing more for every second rarity step.
    /// </summary>
    public List<Find> Loot(Box box, int tier, Func<float> roll)
    {
        var n = BoxCount.Min + (int)(roll() * (BoxCount.Max - BoxCount.Min + 1));
        n = Math.Min(n, BoxCount.Max) + tier / 2;
        var loot = new List<Find>();
        for (var i = 0; i < n; i++)
        {
            var find = Pick(roll, not: loot.Count > 0 ? loot[^1].Id : null, rarity: i == 0 ? tier : null, luck: 1 + tier, among: box.Categories);
            if (find != null) loot.Add(find);
        }
        return loot;
    }

    static string BoxText(string[] lines, Box box, Func<float> roll) => lines.Length == 0 ? ""
        : lines[Math.Min(lines.Length - 1, (int)(roll() * lines.Length))].Replace("{name}", box.Name).Replace("{a}", box.A);

    /// <summary>What she says when a box comes up (with the rarity's cry in front), while she opens it, and when it is empty.</summary>
    public string BoxLine(Box box, int tier, Func<float> roll)
    {
        var cries = Rarities[Math.Clamp(tier, 0, Rarities.Count - 1)].Exclaim;
        var cry = cries.Length == 0 ? "" : cries[Math.Min(cries.Length - 1, (int)(roll() * cries.Length))];
        var body = BoxText(_boxFound, box, roll);
        return cry.Length == 0 ? body : $"{cry} {body}";
    }
    public string BoxOpeningLine(Box box, Func<float> roll) => BoxText(_boxOpening, box, roll);
    public string BoxDoneLine(Box box, Func<float> roll) => BoxText(_boxDone, box, roll);

    /// <summary>How much less likely she is to keep a thing for each one of it she already has (not for gems).</summary>
    public double DuplicateTire { get; set; } = 0.12;
    /// <summary>How long she looks a find over before she says whether she keeps it (seconds).</summary>
    public double PonderSeconds { get; set; } = 1.3;

    /// <summary>
    /// The chance that she keeps a find, with <paramref name="owned"/> of it in her collection and her mischief choice
    /// <paramref name="mischief"/>: its appeal; 1 (and anything of the highest excitement) is always kept; below that she tires
    /// of duplicates of anything but gems and ores (she stockpiles those), and a hoarder's leaning is added.
    /// </summary>
    public double KeepChance(Find find, int owned = 0, string mischief = "")
    {
        if (find.Appeal >= 1 || Excitement(find) >= 4) return 1;
        var p = find.Appeal + _lean.GetValueOrDefault(mischief);
        if (!find.Gem && find.Category != "ore") p -= DuplicateTire * Math.Max(0, owned);
        return Math.Clamp(p, 0, 1);
    }

    /// <summary>What she says while she looks a find over.</summary>
    public string PonderLine(Func<float> roll) => PouchLine(_ponder, null, 0, roll);

    /// <summary>
    /// Her verdict in words: "enough" when she throws away something she has two or more of, else one of the find's own lines
    /// for it, else a general one. <paramref name="owned"/> = how many she had before this one.
    /// </summary>
    public string VerdictLine(Find find, bool keep, int owned, Func<float> roll)
    {
        if (!keep && owned >= 2 && _enough.Length > 0) return PouchLine(_enough, find, owned, roll);
        var own = keep ? find.Kept : find.Tossed;
        return PouchLine(own.Length > 0 ? own : keep ? _kept : _tossed, find, owned + (keep ? 1 : 0), roll);
    }
    string[] _toss = Array.Empty<string>();
    string[] _fetched = Array.Empty<string>();
    string[] _diceThrow = Array.Empty<string>(), _diceRoll = Array.Empty<string>(), _diceLow = Array.Empty<string>(),
        _diceHigh = Array.Empty<string>(), _diceFetched = Array.Empty<string>();

    /// <summary>Chance that, when she takes something out of her pouch, it is one of her dice (if she has any): she throws it and reads the number.</summary>
    public double DiceChance { get; private set; } = 0.35;

    public static Finds Load(string path = Path)
    {
        var f = new Finds();
        if (!FileAccess.FileExists(path)) return f;
        var d = Json.ParseString(FileAccess.GetFileAsString(path)).AsGodotDictionary();
        static string[] Strings(Godot.Collections.Dictionary e, string key) =>
            e.ContainsKey(key) ? e[key].AsGodotArray().Select(x => x.AsString()).ToArray() : Array.Empty<string>();
        static double Num(Godot.Collections.Dictionary e, string key, double fallback) => e.ContainsKey(key) ? e[key].AsDouble() : fallback;
        if (d.ContainsKey("settings"))
        {
            var s = d["settings"].AsGodotDictionary();
            f.GameBoost = Num(s, "game_boost", f.GameBoost);
            f.FavourWeight = Num(s, "favour_weight", f.FavourWeight);
            f.DuplicateTire = Num(s, "duplicate_tire", f.DuplicateTire);
            f.AdmireFactChance = Num(s, "admire_fact", f.AdmireFactChance);
            f.PonderSeconds = Num(s, "ponder_seconds", f.PonderSeconds);
            if (s.ContainsKey("lean"))
                foreach (var (k, v) in s["lean"].AsGodotDictionary()) f._lean[k.AsString()] = v.AsDouble();
            if (s.ContainsKey("swings")) { var a = s["swings"].AsGodotArray(); f.Swings = ((int)a[0].AsDouble(), (int)a[1].AsDouble()); }
        }
        f._found = Strings(d, "found");
        f._ponder = Strings(d, "ponder");
        f._kept = Strings(d, "kept");
        f._tossed = Strings(d, "tossed");
        f._enough = Strings(d, "enough");
        f._again = Strings(d, "again");
        f._admire = Strings(d, "admire");
        f._factLead = Strings(d, "fact_lead");
        if (d.ContainsKey("admire_by"))
            foreach (var (category, lines) in d["admire_by"].AsGodotDictionary())
                f._admireBy[category.AsString()] = lines.AsGodotArray().Select(v => v.AsString()).ToArray();
        f._toss = Strings(d, "toss");
        f._fetched = Strings(d, "fetched");
        if (d.ContainsKey("dice"))
        {
            var dc = d["dice"].AsGodotDictionary();
            f.DiceChance = Num(dc, "chance", f.DiceChance);
            f._diceThrow = Strings(dc, "throw");
            f._diceRoll = Strings(dc, "roll");
            f._diceLow = Strings(dc, "low");
            f._diceHigh = Strings(dc, "high");
            f._diceFetched = Strings(dc, "fetched");
        }
        if (d.ContainsKey("rarities"))
            f.Rarities = d["rarities"].AsGodotArray().Select(v => v.AsGodotDictionary())
                .Select(e => new Rarity(e["id"].AsString(), Math.Max(0, Num(e, "chance", 1)), new Color(e.ContainsKey("colour") ? e["colour"].AsString() : "ffffff"),
                    Num(e, "hold", 0), (int)Num(e, "swings", 0), (int)Num(e, "excitement", 0), Strings(e, "exclaim"))).ToArray();
        if (d.ContainsKey("rarities"))
            f._xp = d["rarities"].AsGodotArray().Select(v => Math.Max(0, Num(v.AsGodotDictionary(), "xp", 10))).DefaultIfEmpty(10).ToArray();
        if (d.ContainsKey("cube"))
        {
            var c = d["cube"].AsGodotDictionary();
            f.CubeNeeds = Math.Max(1, (int)Num(c, "needs", f.CubeNeeds));
            ReadKeeps(c, f._cubeKeeps);
            f.CubeChance = Num(c, "chance", f.CubeChance);
            f.CubeCooldown = Num(c, "cooldown", f.CubeCooldown);
            if (c.ContainsKey("junk_to")) f.CubeJunkTo = Math.Max(0, f.Rarities.ToList().FindIndex(r => r.Id == c["junk_to"].AsString()));
            f._cubeStart = Strings(c, "start");
            f._cubeOpening = Strings(c, "opening");
            f._cubeDone = Strings(c, "done");
        }
        if (d.ContainsKey("cosmetics"))
            f.Cosmetics = d["cosmetics"].AsGodotArray().Select(v => v.AsGodotDictionary()).Select(e => new Cosmetic(
                e["id"].AsString(), e["name"].AsString(), e["about"].AsString(), e["slot"].AsString(),
                Math.Max(0, f.Rarities.ToList().FindIndex(r => r.Id == e["rarity"].AsString())),
                e.ContainsKey("recipe") ? e["recipe"].AsGodotDictionary().ToDictionary(p => p.Key.AsString(), p => (int)p.Value.AsDouble()) : null,
                e.ContainsKey("how") ? e["how"].AsString() : "", e.ContainsKey("say") ? e["say"].AsString() : "",
                e.ContainsKey("skill") ? e["skill"].AsString() : "", e.ContainsKey("level") ? (int)e["level"].AsDouble() : 0,
                e.ContainsKey("with") ? e["with"].AsString() : ""))
                .SelectMany(c =>
                {
                    // a pick is written down once, for the left side: the right one is made with it
                    if (c.Slot != GearArt.LeftSlot) return new[] { c };
                    var other = GearArt.RightSlot + c.Id[GearArt.LeftSlot.Length..];
                    return new[] { c with { Twin = other }, c with { Id = other, Slot = GearArt.RightSlot, Twin = c.Id } };
                }).ToArray();
        if (d.ContainsKey("saving"))
        {
            var g = d["saving"].AsGodotDictionary();
            f.SavingChance = Num(g, "chance", f.SavingChance);
            f.SavingDiveChance = Num(g, "dive", f.SavingDiveChance);
            f._savingDive = Strings(g, "dive_say");
        }
        if (d.ContainsKey("forge"))
        {
            var g = d["forge"].AsGodotDictionary();
            ReadKeeps(g, f._forgeKeeps);
            f._forgeLast = Strings(g, "last_one");
            f._forgeSpare = Strings(g, "spare");
            f._forgeStart = Strings(g, "start");
            f._forgeOpening = Strings(g, "opening");
            f._forgeDone = Strings(g, "done");
            f._craftStart = Strings(g, "craft_start");
        }
        if (d.ContainsKey("wield"))
        {
            var w = d["wield"].AsGodotDictionary();
            f.WieldChance = Num(w, "chance", f.WieldChance);
            f.WieldCooldown = Num(w, "cooldown", f.WieldCooldown);
            f.ShieldChance = Num(w, "shield_chance", f.ShieldChance);
            foreach (var (key, into) in new[] { ("say", f._wieldLines), ("after", f._wieldAfter), ("fight", f._fightLines), ("hit", f._hitLines), ("miss", f._missLines), ("stray", f._strayLines) })
                if (w.ContainsKey(key))
                    foreach (var (cls, lines) in w[key].AsGodotDictionary()) into[cls.AsString()] = lines.AsGodotArray().Select(x => x.AsString()).ToArray();
        }
        if (d.ContainsKey("levels"))
        {
            var l = d["levels"].AsGodotDictionary();
            f.MaxLevel = Math.Max(2, (int)Num(l, "max", f.MaxLevel));
            f.NewFindXp = Math.Max(1, Num(l, "new_find", f.NewFindXp));
            f.DigsFirst = Math.Max(1, Num(l, "digs_first", f.DigsFirst));
            f.DigsLast = Math.Max(1, Num(l, "digs_last", f.DigsLast));
            if (l.ContainsKey("colour")) f.LevelColour = new Color(l["colour"].AsString());
            f._levelUp = Strings(l, "up");
            if (l.ContainsKey("milestones"))
                foreach (var (k, v) in l["milestones"].AsGodotDictionary())
                    if (int.TryParse(k.AsString(), out var at)) f._milestones[at] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        }
        if (d.ContainsKey("categories"))
            f.Categories = d["categories"].AsGodotArray().Select(v => v.AsGodotDictionary())
                .Select(e => new Category(e["id"].AsString(), e.ContainsKey("name") ? e["name"].AsString() : e["id"].AsString(), Num(e, "weight", 1),
                    e.ContainsKey("junk") && e["junk"].AsBool(), Num(e, "appeal", 1), e.ContainsKey("made") && e["made"].AsBool(), e.ContainsKey("listed_in") ? e["listed_in"].AsString() : "")).ToArray();
        if (d.ContainsKey("categories"))
            foreach (var e in d["categories"].AsGodotArray().Select(v => v.AsGodotDictionary()))
                if (e.ContainsKey("xp")) f._categoryXp[e["id"].AsString()] = Math.Max(0, Num(e, "xp", 1));
        var list = new List<Find>();
        if (d.ContainsKey("finds"))
            foreach (var v in d["finds"].AsGodotArray())
            {
                var e = v.AsGodotDictionary();
                if (e.ContainsKey("xp")) f._ownXp[e["id"].AsString()] = Math.Max(0, Num(e, "xp", 0));
                var category = e.ContainsKey("category") ? e["category"].AsString() : "gem";
                var kind = f.Categories.FirstOrDefault(c => c.Id == category);
                var junk = kind?.Junk == true;
                var rarity = e.ContainsKey("rarity") ? Math.Max(0, f.Rarities.ToList().FindIndex(r => r.Id == e["rarity"].AsString())) : 0;
                Dictionary<string, int>? recipe = null;
                if (e.ContainsKey("recipe"))
                {
                    recipe = new Dictionary<string, int>();
                    foreach (var (k, n) in e["recipe"].AsGodotDictionary()) recipe[k.AsString()] = Math.Max(1, (int)n.AsDouble());
                }
                list.Add(new Find(e["id"].AsString(), e["name"].AsString(), e.ContainsKey("a") ? e["a"].AsString() : "a", category, rarity,
                    Math.Clamp(Num(e, "appeal", kind?.Appeal ?? 1), 0, 1), junk, Num(e, "weight", 1), Strings(e, "trivia"), Strings(e, "say"),
                    Strings(e, "kept"), Strings(e, "tossed"), recipe, kind?.Made == true || e.ContainsKey("gift"), e.ContainsKey("great") && e["great"].AsBool(), Strings(e, "spar"), Strings(e, "spar_after"), (int)Num(e, "sides", 0), Strings(e, "hit"), Strings(e, "miss"), Strings(e, "trip"), Strings(e, "trip_after"), e.ContainsKey("starter") && e["starter"].AsBool(), e.ContainsKey("listed_in") ? e["listed_in"].AsString() : kind?.ListedIn ?? "", e.ContainsKey("quiet") && e["quiet"].AsBool(), Strings(e, "admire"), Strings(e, "toss"), Strings(e, "fetched"), Gift: e.ContainsKey("gift"), Sky: e.ContainsKey("sky") && e["sky"].AsBool(), Found: Strings(e, "found")));
            }
        f.All = list;
        if (d.ContainsKey("wish"))
        {
            var w = d["wish"].AsGodotDictionary();
            f.WishSet = Strings(w, "set");
            f.WishAsk = Strings(w, "ask");
            f.Wishes = w["wishes"].AsGodotArray().Select(v => v.AsGodotDictionary())
                .Select(e => new Wish(e["id"].AsString(), e["name"].AsString(), e["note"].AsString(), Strings(e, "say"), Strings(e, "after"),
                    (int)Num(e, "hoard", 0), (int)Num(e, "levels", 0), e.ContainsKey("weapon") && e["weapon"].AsBool(), e.ContainsKey("perk") ? e["perk"].AsString() : "")).ToArray();
        }
        if (d.ContainsKey("boxes"))
        {
            var b = d["boxes"].AsGodotDictionary();
            f.BoxChance = Num(b, "chance", f.BoxChance);
            if (b.ContainsKey("count") && b["count"].AsGodotArray() is { Count: 2 } bc) f.BoxCount = (bc[0].AsInt32(), bc[1].AsInt32());
            f._boxFound = Strings(b, "found");
            f._boxOpening = Strings(b, "opening");
            f._boxDone = Strings(b, "done");
            if (b.ContainsKey("kinds"))
                f.Boxes = b["kinds"].AsGodotArray().Select(v => v.AsGodotDictionary())
                    .Select(e => new Box(e["id"].AsString(), e.ContainsKey("name") ? e["name"].AsString() : e["id"].AsString(),
                        e.ContainsKey("a") ? e["a"].AsString() : "a", Num(e, "weight", 1), Strings(e, "categories"))).ToArray();
        }
        if (d.ContainsKey("games"))
            f.Games = d["games"].AsGodotArray().Select(v => v.AsGodotDictionary())
                .Select(e => new Game(Strings(e, "match").Select(m => m.ToLowerInvariant()).ToArray(), Num(e, "boost", f.GameBoost), Strings(e, "favours"), Num(e, "luck", 1))).ToArray();
        return f;
    }

    /// <summary>What she says when she takes a kept thing out of her pouch to look at it ({name}, {a}, {count} = how many she has).</summary>
    public string AdmireLine(Find find, int count, Func<float> roll) =>
        find.Admire is { Length: > 0 } own ? PouchLine(own, find, count, roll) : PouchLine(_admireBy.TryGetValue(find.Category, out var more) ? _admire.Concat(more).ToArray() : _admire, find, count, roll);
    /// <summary>One of a thing's facts, the <paramref name="turn"/>th in order, with a few words before it; "" when it has none.</summary>
    public string FactLine(Find find, int turn, Func<float> roll) =>
        find.Trivia.Length == 0 ? "" : $"{PouchLine(_factLead, find, 1, roll)} {find.Trivia[turn % find.Trivia.Length]}".TrimStart();
    /// <summary>What she says as she throws a kept thing, and when she has fetched it back.</summary>
    public string TossLine(Find find, int count, Func<float> roll) => PouchLine(find.Toss is { Length: > 0 } own ? own : _toss, find, count, roll);
    public string FetchedLine(Find find, int count, Func<float> roll) => PouchLine(find.Fetched is { Length: > 0 } own ? own : _fetched, find, count, roll);

    /// <summary>
    /// Her dice: what she says as she shakes a die and lets go, and what she says when it has landed on <paramref name="number"/>
    /// ({n} = the number, {sides}, {name}); a 1 and the highest number have lines of their own. Fetched: when it is back in her pouch.
    /// </summary>
    public string DiceThrowLine(Find find, Func<float> roll) => PouchLine(_diceThrow, find, 0, roll);
    public string DiceFetchedLine(Find find, Func<float> roll) => PouchLine(_diceFetched.Length > 0 ? _diceFetched : _fetched, find, 1, roll);
    public string DiceRollLine(Find find, int number, Func<float> roll)
    {
        var own = number == find.Sides && _diceHigh.Length > 0 ? _diceHigh : number == 1 && _diceLow.Length > 0 ? _diceLow : _diceRoll;
        return PouchLine(own, find, 1, roll).Replace("{n}", number.ToString()).Replace("{sides}", find.Sides.ToString());
    }

    static string PouchLine(string[] all, Find? find, int count, Func<float> roll)
    {
        var lines = count > 1 ? all : all.Where(l => !l.Contains("{count}")).ToArray();
        if (lines.Length == 0) return "";
        return lines[Math.Min(lines.Length - 1, (int)(roll() * lines.Length))]
            .Replace("{name}", find?.Name ?? "").Replace("{a}", find?.A ?? "").Replace("{count}", count.ToString());
    }

    // ---- a set that grants a wish (finds.json 'wish'): all of it in her collection = one wish, and the set is gone again ----

    /// <summary>One thing she may wish for. Hoard = that many epic and legendary finds; Levels = digging levels; Weapon = a
    /// legendary weapon she has not made; Perk = something of her own, kept for good.</summary>
    public sealed record Wish(string Id, string Name, string Note, string[] Say, string[] After, int Hoard, int Levels, bool Weapon, string Perk);
    public string[] WishAsk { get; private set; } = Array.Empty<string>();

    /// <summary>The wishes that would give her something now.</summary>
    public List<Wish> OpenWishes(Collection has) => Wishes.Where(w => (w.Perk.Length == 0 || !has.HasPerk(w.Perk))
        && (!w.Weapon || UnmadeLegends(has).Count > 0) && (w.Levels == 0 || LevelFor(has.Xp) < MaxLevel)).ToList();

    public List<Find> UnmadeLegends(Collection has) =>
        All.Where(x => x.Category == "weapon" && x.Rarity == Rarities.Count - 1 && has.Count(x.Id) == 0).ToList();

    /// <summary>A hoard of <paramref name="n"/> epic and legendary things, those she does not have first.</summary>
    public List<Find> Hoard(Collection has, int n, Func<float> roll) =>
        All.Where(x => !x.Made && !x.Junk && x.Rarity >= Rarities.Count - 2 && !WishSet.Contains(x.Id))
            .Select(x => (Find: x, Key: (has.Count(x.Id) == 0 ? 0 : 1) + roll() * 0.999f))
            .OrderBy(x => x.Key).Take(n).Select(x => x.Find).ToList();

    public IReadOnlyList<string> WishSet { get; private set; } = Array.Empty<string>();
    public IReadOnlyList<Wish> Wishes { get; private set; } = Array.Empty<Wish>();

    public bool CanWish(Collection has) => Wishes.Count > 0 && WishSet.Count > 0 && WishSet.All(id => has.Count(id) > 0);

    /// <summary>The part of the set she does not have yet.</summary>
    public List<Find> WishMissing(Collection has) => WishSet.Where(id => has.Count(id) == 0).Select(ById).OfType<Find>().ToList();

    public Find? ById(string id) => All.FirstOrDefault(x => x.Id == id);

    /// <summary>The digging game this window belongs to, if any (a word of its list in the title or the program name).</summary>
    public Game? GameFor(string title, string program)
    {
        var text = $"{title} {program}".ToLowerInvariant();
        return Games.FirstOrDefault(g => g.Match.Any(text.Contains));
    }

    /// <summary>The rarity a dig draws: by the shares, the ones above the first <paramref name="luck"/> times likelier.</summary>
    public int RollRarity(Func<float> roll, double luck = 1)
    {
        double W(int i) => Rarities[i].Chance * (i > 0 ? Math.Max(0, luck) : 1);
        var at = roll() * Enumerable.Range(0, Rarities.Count).Sum(W);
        for (var i = 0; i < Rarities.Count; i++)
        {
            at -= W(i);
            if (at <= 0) return i;
        }
        return 0;
    }

    /// <summary>
    /// Picks what comes up: first the rarity (<see cref="RollRarity"/>, or <paramref name="rarity"/>), then a category that has
    /// something of it (by weight, or <paramref name="category"/>), then a find of both (never one of a 'made' category); the ids in <paramref name="favours"/> are
    /// likelier, and <paramref name="not"/> (the one before) is avoided when there is another. Where nothing has the rarity drawn,
    /// the nearest rarity below it is taken, then above. <paramref name="roll"/> gives numbers from 0 to 1.
    /// </summary>
    public Find? Pick(Func<float> roll, IReadOnlyCollection<string>? favours = null, string? not = null, string? category = null, int? rarity = null, double luck = 1,
        IReadOnlyCollection<string>? among = null)
    {
        // made things (weapons) never come up unless their own category is asked for by name
        var pool = All.Where(x => !x.Gift && !x.Sky && (category == null ? !x.Made : x.Category == category) && (among == null || among.Contains(x.Category))).ToList();
        if (pool.Count == 0) return null;
        var want = rarity ?? RollRarity(roll, luck);
        var tiers = pool.Select(x => x.Rarity).Distinct().ToList();
        var tier = tiers.Where(t => t <= want).DefaultIfEmpty(tiers.Min()).Max();          // the nearest below, else the lowest above
        if (!tiers.Contains(want) && tiers.All(t => t > want)) tier = tiers.Min();
        var options = pool.Where(x => x.Rarity == tier).ToList();
        if (category == null)
        {
            // a category by its weight, among those with something of this rarity; a category with favoured finds in it weighs more,
            // in proportion to how many of its finds of this rarity are favoured (so a game that favours keepsakes digs up more of them)
            var cats = options.Select(x => x.Category).Distinct().ToList();
            double Liked(string id)
            {
                if (favours == null || favours.Count == 0) return 0;
                var all = options.Where(x => x.Category == id).ToList();
                return all.Count(x => favours.Contains(x.Id)) / (double)all.Count;
            }
            double CW(string id) => Math.Max(0.0001, Categories.FirstOrDefault(c => c.Id == id)?.Weight ?? 1) * (1 + (FavourWeight - 1) * Liked(id));
            var c0 = roll() * cats.Sum(CW);
            var chosen = cats[^1];
            foreach (var id in cats)
            {
                c0 -= CW(id);
                if (c0 <= 0) { chosen = id; break; }
            }
            options = options.Where(x => x.Category == chosen).ToList();
        }
        if (options.Count > 1) options = options.Where(x => x.Id != not).ToList();
        double W(Find x) => Math.Max(0.0001, x.Weight) * (favours != null && favours.Contains(x.Id) ? FavourWeight : 1);
        var at = roll() * options.Sum(W);
        foreach (var x in options)
        {
            at -= W(x);
            if (at <= 0) return x;
        }
        return options[^1];
    }

    /// <summary>
    /// What she says about a find. One with facts: an exclamation (the first of its kind, or "another one" with
    /// <paramref name="count"/> = how many she has now) and one of its facts, taken in turn so a new one comes with each find.
    /// Any other: one of its own lines. In front of either, a cry that goes with its rarity (none for junk and the plain ones).
    /// </summary>
    public string Line(Find find, int count, Func<float> roll)
    {
        static string One(string[] lines, Func<float> roll) => lines.Length == 0 ? "" : lines[Math.Min(lines.Length - 1, (int)(roll() * lines.Length))];
        var cry = find.Junk || find.Quiet ? "" : One(RarityOf(find).Exclaim, roll);
        string body;
        if (find.Trivia.Length == 0) body = One(find.Say, roll);
        else
        {
            var head = One(count > 1 && _again.Length > 0 ? _again : find.Found is { Length: > 0 } own ? own : _found, roll)
                .Replace("{name}", find.Name).Replace("{a}", find.A).Replace("{count}", count.ToString());
            body = $"{head} {find.Trivia[Math.Max(0, count - 1) % find.Trivia.Length]}";
        }
        return cry.Length == 0 ? body : $"{cry} {body}";
    }
}

/// <summary>
/// The things she has dug up and kept: how many of each, saved in her user data folder. Written when it changes.
/// </summary>
public sealed class Collection
{
    readonly string _path;
    readonly Dictionary<string, int> _counts = new();
    readonly HashSet<string> _known = new();

    /// <summary>Goes up with every change, so what is worked out from the collection knows when it is out of date.</summary>
    public int Version { get; private set; }

    /// <summary>Find ids that are no longer finds of their own -> the find they are part of now (the sleeping sword of light
    /// is the sword of light, asleep). A saved collection is brought over when it is read.</summary>
    static readonly Dictionary<string, string> Renamed = new() { ["w_light_off"] = "w_light_on" };
    /// <summary>Find ids that are gone: a saved collection drops them (the crowbar she used to dig up is a weapon she forges now).</summary>
    static readonly string[] Gone = { "crowbar" };

    public Collection(string path = "user://collection.json")
    {
        _path = path;
        if (!FileAccess.FileExists(path)) return;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) return;
        var d = parsed.AsGodotDictionary();
        if (!d.ContainsKey("found") || d["found"].VariantType != Variant.Type.Dictionary) return;
        foreach (var (k, v) in d["found"].AsGodotDictionary()) _counts[k.AsString()] = (int)v.AsDouble();
        foreach (var (old, now) in Renamed)                              // a thing that used to be two finds and is one now
            if (_counts.Remove(old, out var n) && n > 0) _counts[now] = Math.Max(_counts.GetValueOrDefault(now), 1);
        foreach (var id in Gone) _counts.Remove(id);
        _known.UnionWith(_counts.Where(c => c.Value > 0).Select(c => c.Key));         // (a file from before discoveries were kept)
        if (d.ContainsKey("known"))
            foreach (var k in d["known"].AsGodotArray().Select(x => x.AsString()))
                if (!Gone.Contains(k)) _known.Add(Renamed.GetValueOrDefault(k, k));
        if (d.ContainsKey("seen")) _seen.UnionWith(d["seen"].AsGodotArray().Select(x => x.AsString()));
        if (d.ContainsKey("xp")) { Xp = d["xp"].AsDouble(); HasXp = true; }
        if (d.ContainsKey("saving"))
            _saving.UnionWith(d["saving"].AsGodotArray().Select(x => x.AsString()));
        if (d.ContainsKey("perks"))
            foreach (var (k, v) in d["perks"].AsGodotDictionary()) _perks[k.AsString()] = v.AsBool();
    }

    /// <summary>Her digging experience: it only ever grows, whatever happens to the things themselves.</summary>
    public double Xp { get; private set; }
    /// <summary>False for a collection from before experience was counted: <see cref="SeedXp"/> works it out once from what she owns.</summary>
    public bool HasXp { get; private set; }

    public void SeedXp(Func<string, double> worth)
    {
        Xp = _counts.Sum(c => c.Value * worth(c.Key));
        HasXp = true;
        if (Total > 0) Save();
    }

    public void AddXp(double amount)
    {
        if (amount <= 0) return;
        Xp += amount;
        HasXp = true;
        Save();
    }

    /// <summary>Debug: sets the experience outright.</summary>
    public void SetXp(double xp)
    {
        Xp = Math.Max(0, xp);
        HasXp = true;
        Save();
    }

    public int Count(string id) => _counts.GetValueOrDefault(id);
    /// <summary>Whether she has ever had one: a discovery stays when the last of them goes.</summary>
    public bool Known(string id) => _known.Contains(id);

    readonly HashSet<string> _seen = new();
    /// <summary>She has seen one for sale but never had one: its picture and name are no secret any more, the rest is.</summary>
    public bool Seen(string id) => _seen.Contains(id) && !Known(id);
    public void See(IEnumerable<string> ids)
    {
        var before = _seen.Count;
        _seen.UnionWith(ids);
        if (_seen.Count > before) Save();
    }

    readonly Dictionary<string, bool> _perks = new();          // what a wish gave for good -> whether she wears it
    public bool HasPerk(string id) => _perks.ContainsKey(id);
    public bool PerkOn(string id) => _perks.GetValueOrDefault(id);
    public void SetPerk(string id, bool on) { _perks[id] = on; Save(); }
    public void DropPerk(string id) { if (_perks.Remove(id)) Save(); }
    readonly HashSet<string> _saving = new();      // weapons and cosmetics the user marked to save up for
    public IReadOnlyCollection<string> Saved => _saving;
    public bool IsSaved(string id) => _saving.Contains(id);
    public void SetSaved(string id, bool on) { if (on ? _saving.Add(id) : _saving.Remove(id)) Save(); }
    /// <summary>How many different things, and how many things in all.</summary>
    public int Kinds => _counts.Count(c => c.Value > 0);
    public int Total => _counts.Values.Sum();

    /// <summary>One more of <paramref name="id"/>; returns how many she has now.</summary>
    public int Add(string id)
    {
        var n = _counts[id] = Count(id) + 1;
        _known.Add(id);
        Save();
        return n;
    }

    /// <summary>Takes <paramref name="n"/> of <paramref name="id"/> out; false (and nothing changes) if she has fewer.</summary>
    public bool Take(string id, int n)
    {
        if (n <= 0 || Count(id) < n) return false;
        _counts[id] = Count(id) - n;
        if (_counts[id] == 0) _counts.Remove(id);
        Save();
        return true;
    }

    /// <summary>Empties it and deletes the file.</summary>
    public void Clear()
    {
        _counts.Clear();
        _known.Clear();
        _seen.Clear();
        _perks.Clear();
        _saving.Clear();
        Xp = 0;
        HasXp = false;
        Version++;
        if (FileAccess.FileExists(_path)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(_path));
    }

    void Save()
    {
        Version++;
        var found = new Godot.Collections.Dictionary();
        foreach (var (k, v) in _counts.OrderBy(c => c.Key)) found[k] = v;
        var perks = new Godot.Collections.Dictionary();
        foreach (var (k, v) in _perks) perks[k] = v;
        using var f = FileAccess.Open(_path, FileAccess.ModeFlags.Write);
        f?.StoreString(Json.Stringify(new Godot.Collections.Dictionary { ["found"] = found, ["known"] = new Godot.Collections.Array<string>(_known.OrderBy(k => k)), ["seen"] = new Godot.Collections.Array<string>(_seen.OrderBy(k => k)), ["xp"] = Math.Round(Xp, 2), ["perks"] = perks, ["saving"] = new Godot.Collections.Array<string>(_saving.OrderBy(k => k)) }, "  "));
    }
}
