using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Godot;
using Lily.Behavior;

namespace Lily.App;

/// <summary>
/// The weapons tab, in shelves instead of one long grid: the basic weapons as a table (a row per type, a column per
/// material), then the themed sets, then the other named weapons by kind. One that fits no kind lands on the last shelf by itself.
/// </summary>
public partial class CharacterWindow
{
    const string WeaponTab = "weapon";

    static readonly (string Id, string Name)[] Materials = { ("wood", "wood"), ("bronze", "bronze"), ("steel", "steel"), ("gold", "gold"), ("gem", "gem") };
    static readonly (string Id, string Name)[] Types =
    {
        ("dagger", "dagger"), ("sword", "sword"), ("longsword", "long sword"), ("greatsword", "greatsword"),
        ("axe", "axe"), ("mace", "mace"), ("hammer", "great hammer"), ("spear", "spear"),
        ("wand", "wand"), ("staff", "staff"), ("shield", "shield"),
    };
    static readonly Regex Basic = new("^w_(wood|bronze|steel|gold|gem)_(dagger|sword|longsword|greatsword|axe|mace|hammer|spear|wand|staff|shield)$");

    VBoxContainer _shelves = null!;

    /// <summary>The themed sets: every one of them shows its pieces in the same order (<see cref="PlaceInSet"/>).</summary>
    static readonly (string Id, string Shelf)[] Arsenals =
    {
        ("norse", "Norse arsenal"), ("roman", "Roman arsenal"), ("japanese", "Japanese arsenal"), ("egyptian", "Egyptian arsenal"),
        ("dwarven", "Dwarven arsenal"), ("elven", "Elven arsenal"), ("scifi", "Sci-fi arsenal"),
    };
    static readonly Regex OfSet = new("^w_(norse|roman|japanese|egyptian|dwarven|elven|scifi)_(.+)$");

    /// <summary>What only some sets have: after the types they all share (<see cref="Types"/>), so those stand in the same places.</summary>
    static readonly string[] Extras = { "longaxe", "greataxe", "pick", "sickle", "flail", "fork", "fan", "standard" };

    public const string Leftovers = "Odds and ends";

    /// <summary>The shelves of the other named weapons, in the order they show; what stands there is said by name, or found by
    /// <see cref="FamilyOf"/>. A new weapon that lands among the odds and ends gets a line here (the self-test says so).</summary>
    static readonly (string Shelf, string[] Ids)[] Kinds =
    {
        ("Daggers and knives", new[] { "w_forest_sword", "w_glow_dagger", "w_wicked_knife", "w_hidden_blade", "w_angel_blades" }),
        ("Swords", new[] { "w_gunblade" }),
        ("Axes", new[] { "w_metal_axe" }),
        ("Key swords", System.Array.Empty<string>()),
        ("Energy weapons", new[] { "w_energy_sword" }),
        ("Light and core blades", System.Array.Empty<string>()),
        ("Great weapons", System.Array.Empty<string>()),
        ("Spears and poles", new[] { "w_trident", "w_stretch_pole" }),
        ("Improvised weapons", new[] { "w_crowbar", "w_battle_pan", "w_saw_hand" }),
        ("Special wands", System.Array.Empty<string>()),
        ("Staffs and rods", System.Array.Empty<string>()),
        ("Instruments", new[]
        {
            "w_triangle", "w_bongos", "w_dream_flute", "w_ocarina", "w_skull_trumpet", "w_war_horn", "w_wind_baton", "w_banjo", "w_lute",
            "w_keytar", "w_harp", "w_metal_guitar",
        }),
        ("Foam guns", System.Array.Empty<string>()),
        (Leftovers, System.Array.Empty<string>()),
    };

    /// <summary>The shelf a named weapon stands on.</summary>
    public static string FamilyOf(Finds.Find f)
    {
        if (OfSet.Match(f.Id) is { Success: true } set) return Arsenals.First(a => a.Id == set.Groups[1].Value).Shelf;
        foreach (var (shelf, ids) in Kinds)
            if (ids.Contains(f.Id)) return shelf;
        return Lily.Body.WandSpells.Of(f.Id) != null ? "Special wands"
            : f.Id.StartsWith("w_key_") ? "Key swords"
            : f.Id.StartsWith("w_saber_") ? "Energy weapons"
            : f.Id.StartsWith("w_light_") || f.Id.StartsWith("w_core_") ? "Light and core blades"
            : f.Id.StartsWith("w_foam_") ? "Foam guns"
            : f.Great ? "Great weapons"
            : f.Id.EndsWith("_staff") || f.Id.EndsWith("_rod") ? "Staffs and rods"
            : f.Id.EndsWith("_sword") ? "Swords"
            : Leftovers;
    }

    /// <summary>Where a piece stands within its themed set: the shared types as the basic weapons have them, then the extras.</summary>
    static int PlaceInSet(Finds.Find f)
    {
        var type = OfSet.Match(f.Id).Groups[2].Value;
        var at = System.Array.FindIndex(Types, t => t.Id == type);
        if (at >= 0) return at;
        at = System.Array.IndexOf(Extras, type);
        return Types.Length + (at < 0 ? Extras.Length : at);
    }

    // the shelves as they stand: each weapon's slot with the look it was made in, and each shelf's title
    readonly List<(Finds.Find Find, Button Button, string Look)> _standing = new();
    readonly List<(string Name, List<Finds.Find> Members, Label Title)> _titles = new();

    /// <summary>All that a weapon's slot shows: the same = the slot can stay.</summary>
    string LookOf(Finds.Find f) => $"{_have.Count(f.Id)} {_have.Known(f.Id)} {_have.Seen(f.Id)} {_have.IsSaved(f.Id)} {f.Id == Selected}";

    /// <summary>The shelves. They are put up once; later only the slots that look different are made anew.</summary>
    void FillWeapons(List<Finds.Find> finds)
    {
        if (_standing.Count != finds.Count || !_standing.Select(s => s.Find.Id).ToHashSet().SetEquals(finds.Select(f => f.Id))) { PutUpShelves(finds); return; }
        for (var i = 0; i < _standing.Count; i++)
        {
            var (find, old, was) = _standing[i];
            if (LookOf(find) is var look && look != was)
            {
                var slot = MakeSlot(find);
                var (grid, at) = (old.GetParent(), old.GetIndex());
                grid.RemoveChild(old);
                old.QueueFree();
                grid.AddChild(slot);
                grid.MoveChild(slot, at);
                _standing[i] = (find, slot, look);
            }
            Slots.Add((find.Id, _have.Count(find.Id), _standing[i].Button));
        }
        foreach (var (name, members, title) in _titles) title.Text = TitleOf(name, members);
    }

    void PutUpShelves(List<Finds.Find> finds)
    {
        _titles.Clear();
        foreach (var child in _shelves.GetChildren()) { _shelves.RemoveChild(child); child.QueueFree(); }
        var basic = finds.Where(f => Basic.IsMatch(f.Id)).ToDictionary(f => f.Id);
        if (basic.Count > 0)
        {
            var table = Shelf("Basic weapons", basic.Values, Materials.Length + 1);
            table.AddChild(new Control());
            foreach (var (_, name) in Materials) table.AddChild(Text(name, 13, Faint, HorizontalAlignment.Center));
            foreach (var (type, name) in Types)
            {
                var label = Text(name, 14, Ink);
                label.CustomMinimumSize = new Vector2(U(110), 0);
                table.AddChild(label);
                foreach (var (material, _) in Materials)
                    if (basic.TryGetValue($"w_{material}_{type}", out var find)) AddSlot(table, find);
                    else table.AddChild(new Control());
            }
        }
        var named = finds.Where(f => !Basic.IsMatch(f.Id)).ToList();
        foreach (var (_, shelf) in Arsenals) Stand(shelf, named.Where(f => FamilyOf(f) == shelf).OrderBy(PlaceInSet).ToList());
        foreach (var (shelf, _) in Kinds) Stand(shelf, named.Where(f => FamilyOf(f) == shelf).ToList());      // (by rarity, as the tab's list is)
        _standing.Clear();
        var byId = finds.ToDictionary(f => f.Id);
        foreach (var (id, _, button) in Slots) _standing.Add((byId[id], button, LookOf(byId[id])));
    }

    void Stand(string shelf, List<Finds.Find> members)
    {
        if (members.Count == 0) return;
        var grid = Shelf(shelf, members, Columns);
        foreach (var find in members) AddSlot(grid, find);
    }

    string TitleOf(string name, List<Finds.Find> members) => $"{name}   {members.Count(f => _have.Known(f.Id))} of {members.Count}";

    /// <summary>A shelf's title, with how many of its weapons she has made, and the grid under it.</summary>
    GridContainer Shelf(string name, IEnumerable<Finds.Find> members, int columns)
    {
        var all = members.ToList();
        var title = Text(TitleOf(name, all), 15, Gold);
        _shelves.AddChild(title);
        _titles.Add((name, all, title));
        var grid = new GridContainer { Columns = columns };
        grid.AddThemeConstantOverride("h_separation", U(6));
        grid.AddThemeConstantOverride("v_separation", U(6));
        _shelves.AddChild(grid);
        return grid;
    }
}
