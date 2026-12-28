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
        var gun = finds.All.First(f => f.Category == "weapon" && f.Recipe is { Count: > 0 });
        inventory.Select(gun.Id);
        Check(inventory.DetailName == gun.Name && inventory.DetailText.Contains("to forge it:") && gun.Recipe!.Keys.All(k => inventory.DetailText.Contains(finds.ById(k)!.Name)),
            $"a weapon still to make shows its recipe ({inventory.DetailText})");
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
        var asked = 0;
        void Asked() => asked++;
        _tray.InventoryRequested += Asked;
        _tray.Menu.EmitSignal(PopupMenu.SignalName.IdPressed, AppTray.InventoryItem);
        _tray.InventoryRequested -= Asked;
        Check(asked == 1, "tray: 'Inventory...' asks for it");
        inventory.Close();
        Check(!inventory.Visible, "and it closes");
        inventory.QueueFree();
        have.Clear();
    }
}
