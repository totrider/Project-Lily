using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;

namespace Lily.App;

public partial class AppQuietTest
{
    // the inventory: a tab per category, a slot per find, shadows for what she lacks, a recipe for a weapon still to make
    async Task TestInventory()
    {
        const string havePath = "user://inventory_selftest_collection.json";
        if (FileAccess.FileExists(havePath)) DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(havePath));
        var finds = Finds.Load();
        var have = new Collection(havePath);
        have.Add("ruby");
        have.Add("ruby");
        var inventory = new CharacterWindow(finds, have);
        AddChild(inventory);
        var dressed = 0;
        inventory.Dress = _ => dressed++;
        inventory.Open(Screen);
        await Delay(0.2);
        var used = finds.Categories.Where(c => finds.All.Any(f => f.Tab == c.Id)).ToList();
        Check(inventory.Visible && inventory.Tabs.Count == used.Count && inventory.Tab == used[0].Id, $"the inventory opens with a tab per category ({inventory.Tabs.Count})");
        var bare = inventory.TabIcons.Where(t => t.Value.Texture == null).Select(t => t.Key).ToList();
        Check(inventory.TabIcons.Count == inventory.Tabs.Count && bare.Count == 0, $"every tab has its own icon (without one: {string.Join(", ", bare)})");
        inventory.ShowTab("gem");
        Check(inventory.Slots.Count == finds.All.Count(f => f.Category == "gem") && inventory.Slots.Single(s => s.Id == "ruby").Count == 2
            && inventory.Selected == "ruby" && inventory.DetailName == "ruby" && inventory.DetailText.Contains(finds.ById("ruby")!.Trivia[0]),
            $"a slot per gem, and the one she has is picked and told about ({inventory.DetailName}: {inventory.DetailText})");
        inventory.Select("diamond");
        Check(inventory.DetailName == "???", $"what she has not found keeps its secret ({inventory.DetailName})");
        inventory.ShowTab("weapon");
        var armoury = finds.All.Where(f => f.Tab == "weapon").Select(f => f.Id).ToHashSet();
        var shown = inventory.Slots.Select(s => s.Id).ToList();
        Check(shown.Count == armoury.Count && armoury.SetEquals(shown)
            && shown.Take(5).SequenceEqual(new[] { "w_wood_dagger", "w_bronze_dagger", "w_steel_dagger", "w_gold_dagger", "w_gem_dagger" }),
            $"every weapon stands once on a shelf, the basic ones first, a row per type ({shown.Count} of {armoury.Count}: {string.Join(", ", shown.Take(6))})");
        var stray = armoury.Where(id => CharacterWindow.FamilyOf(finds.ById(id)!) == CharacterWindow.Leftovers && !shown.Take(55).Contains(id)).ToList();
        Check(stray.Count == 0 && shown.Skip(50).Take(5).SequenceEqual(new[] { "w_wood_shield", "w_bronze_shield", "w_steel_shield", "w_gold_shield", "w_gem_shield" }),
            $"no weapon is left among the odds and ends, and the basic wands, staffs and shields stand with the basic weapons ({string.Join(", ", stray)})");
        var core = new[] { "dagger", "sword", "longsword", "greatsword", "axe", "mace", "hammer", "spear", "wand", "staff", "shield" };
        var uneven = new[] { "norse", "roman", "japanese", "egyptian", "dwarven", "elven", "scifi" }
            .Where(set => !shown.Where(id => id.StartsWith($"w_{set}_")).Take(core.Length).SequenceEqual(core.Select(t => $"w_{set}_{t}"))).ToList();
        Check(uneven.Count == 0, $"every themed set shows its pieces in the same order ({string.Join(", ", uneven)})");
        Check(CharacterWindow.FamilyOf(finds.ById("w_forest_sword")!) == "Daggers and knives" && CharacterWindow.FamilyOf(finds.ById("w_lute")!) == "Instruments"
            && _body.WieldStance("w_forest_sword") == "dagger_guard", "the forest sword is a dagger to her, on the shelf and in her hand");
        var gun = finds.All.First(f => f.Category == "weapon" && f.Recipe is { Count: > 0 });
        inventory.Select(gun.Id);
        Check(inventory.DetailName == gun.Name && inventory.DetailText.Contains("to forge it:") && gun.Recipe!.Keys.All(k => inventory.DetailText.Contains(finds.ById(k)!.Name)),
            $"a weapon still to make shows its recipe ({inventory.DetailText})");
        bool Marked(string id) => CharacterWindow.MarkedSaving(inventory.Slots.Single(s => s.Id == id).Button);
        var ribbons = inventory.Slots.Count(s => CharacterWindow.MarkedSaving(s.Button));
        inventory.SaveButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(ribbons == 0 && Marked(gun.Id) && inventory.Slots.Count(s => CharacterWindow.MarkedSaving(s.Button)) == 1,
            $"what she is saving up for has a ribbon on its slot, and nothing else has ({gun.Name})");
        inventory.SaveButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(!Marked(gun.Id), "the ribbon goes when she stops saving up for it");
        have.SetSaved(gun.Id, true);
        have.Add(gun.Id);
        inventory.Refresh();
        Check(!Marked(gun.Id), "nor does a thing she has carry one");
        have.SetSaved(gun.Id, false);
        have.Take(gun.Id, 1);
        inventory.Refresh();
        inventory.ShowTab("tool");
        Check(new[] { "cube", "frying_pan", "w_portal_gun", "w_gravity_gun" }.All(id => inventory.Slots.Any(s => s.Id == id)), $"the cube, the pan and both guns are tools ({string.Join(", ", inventory.Slots.Select(s => s.Id))})");
        inventory.ShowTab("gem");
        have.Add("diamond");
        inventory.Refresh();
        Check(inventory.Slots.Single(s => s.Id == "diamond").Count == 1, "it follows her collection while open");
        have.Take("diamond", 1);
        inventory.Refresh();
        inventory.Select("diamond");
        var gone = inventory.Slots.Single(s => s.Id == "diamond");
        Check(gone.Count == 0 && gone.Button.GetChild<CanvasItem>(0).Modulate == CharacterWindow.Spent && inventory.DetailName == finds.ById("diamond")!.Name
            && new Collection(havePath).Known("diamond"), $"the last one gone, the discovery stays, also after a restart ({inventory.DetailName})");
        void Click(Vector2 at)
        {
            foreach (var down in new[] { true, false })
                inventory.PushInput(new InputEventMouseButton { ButtonIndex = MouseButton.Left, Pressed = down, Position = at, GlobalPosition = at });
        }
        Check(!inventory.AlwaysOnTop, "the inventory is an ordinary window: others can cover it");
        var size = (Vector2)inventory.Size;
        foreach (var edge in new[] { new Vector2(1, size.Y / 2), new Vector2(size.X - 2, size.Y / 2), new Vector2(size.X / 2, 1), new Vector2(size.X / 2, size.Y - 2), new Vector2(size.X / 3, 28) })
        {
            var before = inventory.Drags;
            Click(edge);
            Check(inventory.Drags == before + 1, $"the inventory can be taken hold of at its edge and top bar ({edge} of {size})");
        }
        await Delay(0.2);                            // (the slots were just made anew: let them be laid out)
        var drags = inventory.Drags;
        var ruby = inventory.Slots.Single(s => s.Id == "ruby").Button;
        var presses = 0;                             // (counted as they arrive: a button is only pressed under a real, hovering pointer)
        ruby.GuiInput += e => { if (e is InputEventMouseButton { Pressed: true }) presses++; };
        Click(ruby.GetGlobalRect().GetCenter());
        Check(presses == 1 && inventory.Drags == drags, $"a click on a find goes to the find and drags nothing (presses {presses}, drags {drags} to {inventory.Drags})");
        var asked = 0;
        void Asked() => asked++;
        _tray.InventoryRequested += Asked;
        _tray.Menu.EmitSignal(PopupMenu.SignalName.IdPressed, AppTray.InventoryItem);
        _tray.InventoryRequested -= Asked;
        Check(asked == 1, "tray: 'Inventory...' asks for it");
        inventory.Close();
        inventory.Open(Screen);
        Check(dressed == 2, $"its taskbar picture is set each time it is shown ({dressed})");
        inventory.Close();
        Check(!inventory.Visible, "and it closes");
        inventory.QueueFree();
        have.Clear();
    }
}
