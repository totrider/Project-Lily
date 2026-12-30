using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

// The looks of her bow and string: the pictures, the rig that draws them, the window for a very long bow, an outfit's own gear
// and the Gear tab of the wardrobe.
public partial class AppQuietTest
{
    async Task TestGear()
    {
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        var state = ContractState.LoadOrNew(ContractText.Load(), "user://gear_selftest.json");
        state.Signed = true;
        state.Choices["mischief"] = "cheeky";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { MissChance = 0, FarShotChance = 0, NextArrowChance = 0, UrgeScale = 0 };
        brain.Collection = new Collection("user://gear_selftest_collection.json");
        brain.Collection.Clear();
        AddChild(brain);
        const string settings = "user://gear_selftest.cfg";
        DirAccess.RemoveAbsolute(ProjectSettings.GlobalizePath(settings));
        brain.StartOutfits(Outfits.Load(), settings);
        brain.SetOutfitChoice(Outfits.Own);
        var rig = _sprite.Rig!;

        // ---- the data and its pictures ----
        var looks = brain.Finds.Cosmetics.Where(c => GearArt.IsSlot(c.Slot)).ToList();
        Check(GearArt.Bows.Count == 12 && GearArt.Strings.Count == 12 && looks.Count == 24
            && looks.All(c => (c.Slot == GearArt.BowSlot ? GearArt.Bows.ContainsKey(c.Id) : GearArt.Strings.ContainsKey(c.Id)) && GearArt.Held(c.Id) != null),
            $"gear: twelve bows and twelve strings, each with its picture ({looks.Count})");
        Check(looks.All(c => c.Id == GearArt.Own(c.Slot) ? c.Recipe == null && brain.Collection.HasPerk(c.Id) : c.Recipe is { Count: > 0 } && !brain.Collection.HasPerk(c.Id)),
            "gear: the first bow and string are hers, the others have a recipe");
        Check(GearArt.Bows.Values.All(b => b.Sheet.GetWidth() == b.Size.X * b.Frames && b.Sheet.GetHeight() == b.Size.Y * b.Steps)
            && GearArt.Strings.Values.All(s => s.Sheet.GetWidth() == s.Period && s.Sheet.GetHeight() == s.Rows * s.Frames), "gear: every sheet has the size its data says");
        Check(rig.BowLook == GearArt.OwnBow && rig.StringLook == GearArt.OwnString, $"gear: she starts with the horn bow and a linen string ({rig.BowLook}, {rig.StringLook})");

        // ---- an outfit's own gear, else the main one's ----
        foreach (var c in looks) brain.Collection.SetPerk(c.Id, false);
        var main = Brain.MainId(brain.MainOutfit);
        Check(brain.SetOutfitPiece(main, GearArt.BowSlot, "bow_moon") && brain.SetOutfitPiece(main, GearArt.StringSlot, "string_star")
            && rig.BowLook == "bow_moon" && rig.StringLook == "string_star", $"gear: picked for the outfit she has on, she has it at once ({rig.BowLook}, {rig.StringLook})");
        Check(brain.OutfitGear("christmas", GearArt.BowSlot) == "bow_moon" && brain.OutfitGear("main2", GearArt.StringSlot) == "string_star", "gear: an outfit with none of its own goes with the main outfit's");
        brain.SetOutfitPiece("christmas", GearArt.BowSlot, "bow_candy");
        brain.SetOutfitChoice("christmas");
        Check(rig.BowLook == "bow_candy" && rig.StringLook == "string_star", $"gear: one with a bow of its own brings it, and the main one's string ({rig.BowLook}, {rig.StringLook})");
        brain.SetOutfitPiece("christmas", GearArt.BowSlot, GearArt.OwnBow);
        Check(rig.BowLook == GearArt.OwnBow, "gear: her first bow can be picked over the main outfit's");
        brain.SetOutfitChoice(Outfits.Own);
        Check(rig.BowLook == "bow_moon" && !brain.SetOutfitPiece(main, GearArt.StringSlot, "bow_horn"), "gear: and back; a bow is no string");

        // ---- shooting with every bow ----
        async Task Shot(string bow, string strip, Func<Task>? aiming = null)
        {
            await WaitUntil(() => _body.IdleOnGround && brain.Arrow is not { Flying: true } and not { Bursting: true } and not { Lingering: true }, 20);
            _body.AbortWalk();
            _win.Position = new Vector2I(300, GroundY);
            _body.StartOnGround();
            _body.SetWandering(false);
            _pointer = new Vector2I(900, 500);
            brain.SetOutfitPiece(main, GearArt.BowSlot, bow);
            brain.SetOutfitPiece(main, GearArt.StringSlot, strip);
            brain.DebugArrow("magic");
            await WaitUntil(() => rig.BowInView && !rig.PouchMode && rig.Pull > 5f, 20);
            if (aiming != null) await aiming();
            await WaitUntil(() => brain.Arrow is { Flying: true }, 15);
            await WaitUntil(() => !rig.Front.Visible, 20);              // (her hand has left the pouch too)
        }
        var changed = "";
        await Shot("bow_wing", "string_fire", async () =>
        {
            Check(rig.GearMoves && !rig.LongBow && _body.LongBowWindow is not { Active: true }, "gear: a moving bow moves while she holds it, inside her own window");
            var was = rig.GearFrame;
            await WaitUntil(() => rig.GearFrame != was, 3);
            Check(rig.GearFrame != was, $"gear: its picture changes ({was} -> {rig.GearFrame})");
            brain.SetOutfitPiece(main, GearArt.BowSlot, "bow_heart");
            changed = rig.BowLook;
        });
        Check(changed == "bow_wing" && rig.BowLook == "bow_heart" && !rig.GearMoves, $"gear: another bow waits until the one in her hands is away ({changed}, then {rig.BowLook})");

        await Shot("bow_tall", "string_linen", async () =>
        {
            var window = _body.LongBowWindow;
            Check(rig.LongBow && window is { Active: true } && _sprite.WholeWindow, "gear: the yumi is too long for her window and gets one of its own");
            await WaitUntil(() => window is { Ready: true }, 3);
            Check(!rig.GearMoves, "gear: a bow and string that stand still need no clock");
        });
        await WaitUntil(() => _body.LongBowWindow is { Active: false }, 5);
        Check(_body.LongBowWindow is { Active: false, Ready: false } && !_sprite.WholeWindow, "gear: and it is put away with the bow");

        await Shot("bow_tall", "string_bolt", async () =>
        {
            _body.BeginCarry();
            await Delay(0.1);
            Check(_body.LongBowWindow is { Active: false } && !_sprite.WholeWindow && !rig.BowInView, "gear: picked up while she aims, the long bow is gone at once");
            _body.EndCarry();
            brain.DebugArrow("magic");
        });

        var light = Effects.Light;
        Effects.Light = true;
        await Shot("bow_moon", "string_star", () =>
        {
            Check(!rig.GearMoves && rig.GearFrame == 0, "gear: performance mode shows the still picture");
            return Task.CompletedTask;
        });
        Effects.Light = light;

        await TestGearTab(brain, main);

        brain.QueueFree();
        bubble.QueueFree();
        _body.Wear("", false);
        _body.WearGear(GearArt.OwnBow, GearArt.OwnString);
        await Delay(0.2);
    }

    async Task TestGearTab(Brain brain, string main)
    {
        foreach (var c in brain.Finds.Cosmetics.Where(c => GearArt.IsSlot(c.Slot) && c.Id != GearArt.Own(c.Slot))) brain.Collection.DropPerk(c.Id);
        brain.ResetOutfit(main);
        brain.SetMainOutfit(brain.MainOutfit);
        var window = new CharacterWindow(brain.Finds, brain.Collection) { Her = brain, Wearer = _sprite };
        AddChild(window);
        window.Open(Screen);
        await Delay(0.2);
        window.ShowPage(CharacterWindow.WardrobePage);
        byte[] Side() => window.SidePreviewPicture!.GetImage().GetData();
        window.Edit(main);
        window.ShowPart("head");
        var walking = Side();
        Check(window.SectionTabs.Count == 2 && window.Section == CharacterWindow.OutfitSection && window.PartTabs["halo"].Visible
            && new[] { "bow", "string", "wings" }.All(p => !window.PartTabs[p].Visible), "gear tab: Outfit and Gear at the top; among the clothes no bow, string or wings");
        window.SectionTabs[CharacterWindow.GearSection].EmitSignal(BaseButton.SignalName.Pressed);
        var aiming = Side();
        Check(window.Part == GearArt.BowSlot && window.PartTabs.Where(t => t.Value.Visible).Select(t => t.Key).SequenceEqual(new[] { "bow", "string", "wings" }) && window.CosmeticSlots.Count == 12 && !aiming.SequenceEqual(walking) && !window.AimMoves,
            $"gear tab: it opens on the bows and shows her aiming ({window.CosmeticSlots.Count} bows)");
        window.PickCosmetic("bow_moon");
        await Delay(0.2);
        Check(window.Trying.SequenceEqual(new[] { "bow_moon" }) && window.CosmeticText.Contains("to make it:") && window.MakeButton.Visible && window.AimMoves && !Side().SequenceEqual(aiming)
            && _sprite.Rig!.BowLook == GearArt.OwnBow, $"gear tab: a bow still to be made is shown in her hands, moving, with what it takes ({string.Join(",", window.Trying)}; {window.CosmeticText.Replace("\n", " ")}; {window.MakeButton.Visible}; {window.AimMoves}; {_sprite.Rig!.BowLook}; {Side().SequenceEqual(aiming)}; {Effects.Light})");
        Check(window.GridHeight >= window.GridRows(2), $"gear tab: two rows of bows still show ({window.GridHeight} of {window.GridRows(2)})");
        var clock = System.Diagnostics.Stopwatch.StartNew();
        var aim = _sprite.AimPreview(Array.Empty<string>(), null, false, "bow_moon", "string_star")!;
        for (var i = 0; i < 10; i++) aim(i);
        Check(clock.ElapsedMilliseconds < 1500, $"gear tab: ten pictures of her aiming are put together quickly ({clock.ElapsedMilliseconds} ms)");
        window.ShowPart(GearArt.StringSlot);
        window.PickCosmetic("string_vine");
        Check(window.CosmeticSlots.Count == 12 && window.Trying.SequenceEqual(new[] { "bow_moon", "string_vine" }), "gear tab: a string is tried on together with the bow");
        var wide = window.UndoButton.GetParent<Control>().GetCombinedMinimumSize().X;
        var room = window.UndoButton.GetParent<Control>().Size.X;
        var top = window.AutoTick.GetParent<Control>();
        Check(wide <= room && top.GetGlobalRect().End.X <= window.Size.X && window.UndoButton.GetGlobalRect().End.X <= window.Size.X, $"gear tab: all the buttons fit (the row is {wide} of {room}, the top ends at {top.GetGlobalRect().End.X} of {window.Size.X})");
        window.ClearTryButton.EmitSignal(BaseButton.SignalName.Pressed);
        window.ShowPart("head");
        Check(!window.AimMoves && Side().SequenceEqual(walking), "gear tab: on another tab she is seen from the side again, and nothing runs");

        // made in her cube, it goes to the main outfit; an outfit without its own says so
        brain.Collection.SetPerk("bow_heart", false);
        window.ShowSection(CharacterWindow.GearSection);
        Check(window.Part == GearArt.StringSlot, "gear tab: it comes back on the part it was on");
        window.ShowPart(GearArt.BowSlot);
        window.PickCosmetic("bow_heart");
        Check(brain.OutfitCosmetic(main, GearArt.BowSlot) == "bow_heart" && _sprite.Rig!.BowLook == "bow_heart", "gear tab: one she has goes into the outfit and into her hands");
        window.Edit("halloween");
        var same = window.CosmeticSlots.Count == 12 && brain.OutfitCosmetic("halloween", GearArt.BowSlot) == null && brain.OutfitGear("halloween", GearArt.BowSlot) == "bow_heart";
        window.PickCosmetic(GearArt.OwnBow);
        Check(same && brain.OutfitGear("halloween", GearArt.BowSlot) == GearArt.OwnBow && _sprite.Rig!.BowLook == "bow_heart", "gear tab: another outfit goes along with the main one until it has its own");

        // undo, and emptying one half only
        window.Edit(main);
        brain.SetOutfitPiece(main, "head", "santa_hat");
        window.ShowPart("head");
        var steps = window.UndoSteps;
        var before = brain.OutfitItems(main).ToArray();
        window.ResetButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(before.Length == 2 && brain.OutfitItems(main).SequenceEqual(new[] { "bow_heart" }) && window.ResetButton.Disabled && window.UndoSteps == steps + 1,
            $"undo: emptying the outfit on the clothes' tab leaves her gear ({string.Join(", ", brain.OutfitItems(main))})");
        window.Edit("halloween");
        window.UndoButton.EmitSignal(BaseButton.SignalName.Pressed);
        Check(brain.OutfitItems(main).SequenceEqual(before) && window.Editing == main && _body.Outfit.Contains("santa_hat"), $"undo: the emptied outfit is back, on her too ({_body.Outfit})");
        window.PickCosmetic("bow_heart");                                        // (not on this tab: nothing happens)
        window.ShowPart(GearArt.BowSlot);
        window.PickCosmetic("bow_moon");
        window.ClearTryButton.EmitSignal(BaseButton.SignalName.Pressed);
        window.Undo();
        var again = window.Trying.SequenceEqual(new[] { "bow_moon" });
        window.Undo();
        Check(again && window.Trying.Count == 0 && window.UndoSteps == steps, $"undo: what was tried on comes back too, one step at a time ({window.UndoSteps} of {steps})");
        while (window.UndoSteps > 0) window.Undo();
        Check(window.UndoButton.Disabled && brain.OutfitCosmetic("halloween", GearArt.BowSlot) == null, "undo: all the way back, then the button is off");

        if (OS.GetEnvironment("LILY_GEAR_SHOTS") is { Length: > 0 } dir)
        {
            foreach (var bow in GearArt.Bows.Keys)
            {
                var strip = GearArt.Strings.Keys.ElementAt(GearArt.Bows.Keys.ToList().IndexOf(bow));
                _sprite.AimPreview(Array.Empty<string>(), null, false, bow, strip)!(3).GetImage().SavePng($"{dir}/aim_{bow}.png");
                GearArt.Icon(bow)!.GetImage().SavePng($"{dir}/icon_{bow}.png");
                GearArt.Icon(strip)!.GetImage().SavePng($"{dir}/icon_{strip}.png");
                GearArt.Held(bow)!.GetImage().SavePng($"{dir}/held_{bow}.png");
            }
        }
        window.Close();
        window.QueueFree();
    }
}
