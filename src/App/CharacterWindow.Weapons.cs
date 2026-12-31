using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Godot;
using Lily.Behavior;

namespace Lily.App;

/// <summary>
/// The weapons tab, in shelves instead of one long grid: the basic weapons as a table (a row per type, a column per
/// material), then the named weapons by family. A weapon that fits no family lands on the last shelf by itself.
/// </summary>
public partial class CharacterWindow
{
    const string WeaponTab = "weapon";

    static readonly (string Id, string Name)[] Materials = { ("wood", "wood"), ("bronze", "bronze"), ("steel", "steel"), ("gold", "gold"), ("gem", "gem") };
    static readonly (string Id, string Name)[] Types =
    {
        ("dagger", "dagger"), ("sword", "sword"), ("longsword", "long sword"), ("greatsword", "greatsword"),
        ("axe", "axe"), ("mace", "mace"), ("hammer", "great hammer"), ("spear", "spear"),
    };
    static readonly Regex Basic = new("^w_(wood|bronze|steel|gold|gem)_(dagger|sword|longsword|greatsword|axe|mace|hammer|spear)$");

    VBoxContainer _shelves = null!;

    /// <summary>The shelf a named weapon stands on, in the order the shelves show.</summary>
    static readonly string[] Families = { "Norse arsenal", "Roman arsenal", "Japanese arsenal", "Egyptian arsenal", "Dwarven arsenal", "Elven arsenal", "Sci-fi arsenal", "Special wands", "Swords", "Key swords", "Light and core blades", "Great weapons", "Foam guns", "Odds and ends" };

    static string FamilyOf(Finds.Find f) =>
        f.Id.StartsWith("w_norse_") ? "Norse arsenal"
        : f.Id.StartsWith("w_roman_") ? "Roman arsenal"
        : f.Id.StartsWith("w_japanese_") ? "Japanese arsenal"
        : f.Id.StartsWith("w_egyptian_") ? "Egyptian arsenal"
        : f.Id.StartsWith("w_dwarven_") ? "Dwarven arsenal"
        : f.Id.StartsWith("w_elven_") ? "Elven arsenal"
        : f.Id.StartsWith("w_scifi_") ? "Sci-fi arsenal"
        : Lily.Body.WandSpells.Of(f.Id) != null ? "Special wands"
        : f.Id.StartsWith("w_key_") ? "Key swords"
        : f.Id.StartsWith("w_light_") || f.Id.StartsWith("w_core_") ? "Light and core blades"
        : f.Id.StartsWith("w_foam_") ? "Foam guns"
        : f.Great ? "Great weapons"
        : f.Id.EndsWith("_sword") || f.Id == "w_gunblade" ? "Swords"
        : "Odds and ends";

    void FillWeapons(List<Finds.Find> finds)
    {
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
        foreach (var family in Families)
        {
            var members = named.Where(f => FamilyOf(f) == family).ToList();      // (by rarity, as the tab's list is)
            if (members.Count == 0) continue;
            var grid = Shelf(family, members, Columns);
            foreach (var find in members) AddSlot(grid, find);
        }
    }

    /// <summary>A shelf's title, with how many of its weapons she has made, and the grid under it.</summary>
    GridContainer Shelf(string name, IEnumerable<Finds.Find> members, int columns)
    {
        var all = members.ToList();
        _shelves.AddChild(Text($"{name}   {all.Count(f => _have.Known(f.Id))} of {all.Count}", 15, Gold));
        var grid = new GridContainer { Columns = columns };
        grid.AddThemeConstantOverride("h_separation", U(6));
        grid.AddThemeConstantOverride("v_separation", U(6));
        _shelves.AddChild(grid);
        return grid;
    }
}
