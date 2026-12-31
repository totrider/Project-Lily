using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

// Loading ahead: pictures that are kept, the wardrobe's small sheet, the window put together before it is opened, and "Save memory".
public partial class AppQuietTest
{
    async Task TestAhead()
    {
        static byte[]? Look(Texture2D? t) => t?.GetImage().GetData();
        var saved = Ahead.Save;
        Ahead.Set(false);

        // ---- the small sheet shows exactly what the full ones do ----
        var wrong = new List<string>();
        foreach (var item in Clothes.Items.Where(i => Clothes.Installed(i.Id)))
        {
            var one = new[] { item.Id };
            byte[]?[] Views() => new[] { Look(_sprite.ItemPicture(item.Id)), Look(_sprite.Preview(one)), Look(_sprite.SidePreview(one)) };
            _sprite.UseSmall = true;
            var before = _sprite.FullSheets;
            var small = Views();
            if (_sprite.FullSheets != before) wrong.Add($"{item.Id}: is not on it");
            _sprite.UseSmall = false;
            var full = Views();
            for (var i = 0; i < small.Length; i++)
                if (small[i] == null != (full[i] == null) || small[i] != null && !small[i]!.SequenceEqual(full[i]!)) { wrong.Add($"{item.Id}: view {i} differs"); break; }
        }
        _sprite.UseSmall = true;
        Check(wrong.Count == 0 && _sprite.SmallFiles.Count > 0,
            $"ahead: the wardrobe's small sheet shows every piece as the full sheets do (else run lily_items_small.py; {(wrong.Count == 0 ? "all" : string.Join("; ", wrong.Take(8)))})");

        // ---- put together before it is opened ----
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://ahead_selftest.json");
        state.Signed = true;
        var bubble = new SpeechBubble(_win, Vector2I.Zero, () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load());
        brain.Collection = new Collection("user://ahead_selftest_collection.json");
        brain.Collection.Clear();
        brain.Collection.Add("w_wood_dagger");
        AddChild(brain);
        brain.StartOutfits(Outfits.Load(), "user://ahead_selftest.cfg");
        var window = new CharacterWindow(brain.Finds, brain.Collection) { Her = brain, Wearer = _sprite };
        AddChild(window);
        window.Prepare();
        Check(!window.Visible && window.Tabs.Count > 0 && brain.Finds.All.All(f => !BodySprite.HasFindPicture(f.Id) || ReferenceEquals(BodySprite.FindPicture(f.Id), BodySprite.FindPicture(f.Id))),
            $"ahead: the window is put together unseen, and the finds' pictures are kept ({Ahead.Kept})");
        window.Open(Screen);
        await Delay(0.2);
        Check(window.Visible && window.Slots.Count > 0 && window.Slots.Any(s => s.Id == window.Selected), "ahead: opened, it shows its first tab as ever");

        // ---- the weapon shelves stay up ----
        window.ShowTab("weapon");
        var first = window.Slots.ToDictionary(s => s.Id, s => s.Button);
        window.ShowTab("gem");
        window.ShowTab("weapon");
        Check(first.Count == window.Slots.Count && window.Slots.All(s => s.Button == first[s.Id] && s.Button.IsInsideTree()), $"ahead: the weapon shelves are the same ones when she comes back to them ({first.Count})");
        window.Select("w_wood_sword");
        var other = window.Slots.Where(s => s.Button != first[s.Id]).Select(s => s.Id).ToHashSet();
        Check(other.SetEquals(new[] { "w_wood_dagger", "w_wood_sword" }) && window.DetailName.Length > 0, $"ahead: picking another makes only those two slots anew ({string.Join(", ", other)})");
        brain.Collection.Add("w_steel_axe");
        window.Refresh();
        var axe = window.Slots.Single(s => s.Id == "w_steel_axe");
        Check(axe.Count == 1 && axe.Button != first["w_steel_axe"] && window.Slots.Single(s => s.Id == "w_gold_axe").Button == first["w_gold_axe"] && axe.Button.GetIndex() + 1 == first["w_gold_axe"].GetIndex(),
            "ahead: a weapon just made shows in its old place");

        // ---- browsing the wardrobe unpacks no full sheets ----
        window.ShowPage(CharacterWindow.WardrobePage);
        var unpacked = _sprite.FullSheets;
        foreach (var part in window.PartTabs.Keys.ToList()) window.ShowPart(part);
        Check(_sprite.FullSheets == unpacked, $"ahead: looking through the wardrobe unpacks no full sheet ({_sprite.FullSheets - unpacked} more)");
        window.Close();
        window.QueueFree();

        // ---- save memory ----
        var sheet = new SettingsWindow();
        AddChild(sheet);
        sheet.Open(Screen);
        await Delay(0.3);
        Check(sheet.MemoryTick is { Checked: false }, "ahead: 'Save memory' is off at first");
        sheet.MemoryTick!.Press();
        Ahead.Load();
        BodySprite.FindPicture("ruby");
        Check(Ahead.Save && Ahead.Kept == 0, "ahead: ticked it is remembered, and no pictures are kept");
        var was = _sprite.Outfit;
        _sprite.SetOutfit("halloween");
        var dressed = Look(_sprite.Preview(new[] { "santa_hat" }));
        Check(_sprite.FullSheets == 0 && _sprite.Outfit == "halloween" && dressed != null, $"ahead: saving memory, dressing her leaves nothing unpacked ({_sprite.FullSheets})");
        var thrifty = new CharacterWindow(brain.Finds, brain.Collection) { Her = brain, Wearer = _sprite };
        AddChild(thrifty);
        thrifty.Prepare();
        var waited = thrifty.Tabs.Count == 0;
        thrifty.Open(Screen);
        thrifty.ShowTab("weapon");
        Check(waited && thrifty.Slots.Count == first.Count, "ahead: saving memory, the window is only made when it is opened, and works the same");
        thrifty.QueueFree();
        _sprite.SetOutfit(was);
        sheet.MemoryTick.Press();
        Check(!Ahead.Save, "ahead: and off again");
        sheet.QueueFree();
        Ahead.Set(saved);
        brain.QueueFree();
        bubble.QueueFree();
    }
}
