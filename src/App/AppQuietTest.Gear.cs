using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Platform;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

// The looks of her bow, its string and her pickaxe: the pictures, the rig that draws them, the window for a very long bow, an outfit's own gear
// and the Gear tab of the wardrobe.
public partial class AppQuietTest
{
    // four groups of their own, so they can run side by side
    Task TestGear() => WithGear(TestBows, false);
    Task TestGearPick() => WithGear(TestPickaxe);
    Task TestGearClaw() => WithGear(TestClawGear);
    Task TestGearTab() => WithGear(TestGearTab);

    /// <summary>A Lily with a wardrobe of her own for one of them; <paramref name="owned"/> = every look is hers already.</summary>
    async Task WithGear(Func<Brain, string, Task> test, bool owned = true)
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
        if (owned) foreach (var c in brain.Finds.Cosmetics.Where(c => GearArt.IsSlot(c.Slot))) brain.Collection.SetPerk(c.Id, false);

        await test(brain, Brain.MainId(brain.MainOutfit));

        brain.QueueFree();
        bubble.QueueFree();
        _body.Wear("", false);
        _body.WearGear(GearArt.OwnBow, GearArt.OwnString);
        _body.WearPick("", "", "", "");
        _body.WearClaw("", "", "", "");
        await Delay(0.2);
    }

    async Task TestBows(Brain brain, string main)
    {
        var rig = _sprite.Rig!;

        // ---- the data and its pictures ----
        var looks = brain.Finds.Cosmetics.Where(c => GearArt.IsSlot(c.Slot)).ToList();
        Check(GearArt.Bows.Count == 12 && GearArt.Strings.Count == 12 && looks.Count == 24 + GearArt.Parts.Count + GearArt.ClawParts.Count + GearArt.Cords.Count + 36 && GearArt.Rods.Count == 12 && GearArt.Lines.Count == 12 && GearArt.Bobbers.Count == 12 && GearArt.Parts.Count == 52 && GearArt.ClawParts.Count == 30 && GearArt.Cords.Count == 11
            && looks.All(c => (c.Slot == GearArt.BowSlot ? GearArt.Bows.ContainsKey(c.Id) : c.Slot == GearArt.StringSlot ? GearArt.Strings.ContainsKey(c.Id)
                    : c.Slot == GearArt.RodSlot ? GearArt.Rods.ContainsKey(c.Id) : c.Slot == GearArt.LineSlot ? GearArt.Lines.ContainsKey(c.Id) : c.Slot == GearArt.BobberSlot ? GearArt.Bobbers.ContainsKey(c.Id)
                    : c.Slot == GearArt.CordSlot ? GearArt.Cords.ContainsKey(c.Id) : GearArt.IsClaw(c.Slot) ? GearArt.ClawParts.ContainsKey(c.Id) : GearArt.Parts.ContainsKey(c.Id))
                && GearArt.Held(c.Id) != null && GearArt.Icon(c.Id) != null),
            $"gear: twelve bows, twelve strings and the parts of the pickaxe, the claw line and the fishing rod, each with its picture ({looks.Count}, {GearArt.Parts.Count} parts)");
        Check(looks.All(c => c.Id == GearArt.Own(c.Slot) ? c.Recipe == null && brain.Collection.HasPerk(c.Id) : c.Recipe is { Count: > 0 } && !brain.Collection.HasPerk(c.Id)),
            "gear: the first of each slot is hers, the others have a recipe");
        Check(GearArt.Bows.Values.All(b => b.Sheet.GetWidth() == b.Size.X * b.Frames && b.Sheet.GetHeight() == b.Size.Y * b.Steps)
            && GearArt.Strings.Values.All(s => s.Sheet.GetWidth() == s.Period && s.Sheet.GetHeight() == s.Rows * s.Frames), "gear: every sheet has the size its data says");
        Check(GearArt.Rods.Values.All(r => r.Sheet.GetWidth() == r.Size.X * r.Frames && r.Sheet.GetHeight() == r.Size.Y && r.Sag(r.Tip.X, 12f) == 12f && r.Sag(r.Grip.X + 4f, 12f) == 0f)
            && GearArt.Bobbers.Values.All(b => b.Sheet.GetWidth() == b.Size.X * b.Frames && b.Sheet.GetHeight() == b.Size.Y * 3 && b.Ties.Length == 3)
            && GearArt.Lines.Values.All(s => s.Sheet.GetWidth() == s.Period && s.Sheet.GetHeight() == s.Rows * s.Frames), "fishing rod: rods, lines and bobbers have the sizes their data says, and a rod bends at its tip, not at her hand");
        Check(rig.BowLook == GearArt.OwnBow && rig.StringLook == GearArt.OwnString, $"gear: she starts with the horn bow and a linen string ({rig.BowLook}, {rig.StringLook})");

        // ---- an outfit's own gear, else the main one's ----
        foreach (var c in looks) brain.Collection.SetPerk(c.Id, false);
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
    }

    async Task TestClawGear(Brain brain, string main)
    {
        var rig = _sprite.Rig!;
        await WaitUntil(() => _body.IdleOnGround && !_body.Pouching, 20);
        var parts = GearArt.ClawParts.Values.ToList();
        Check(parts.All(p => p.Sheet.GetWidth() == p.Size.X * (p.Clips.Values.Max(c => c.Shots.Max()) + 1) && p.Clips.Values.All(c => c.Back < c.Shots.Length) && p.Sheet.GetHeight() == p.Size.Y * Math.Max(1, p.Cords.Length))
            && GearArt.Cords.Values.All(c => c.Sheet.GetWidth() == c.Period && c.Sheet.GetHeight() == c.Rows * c.Frames), "claw line: every sheet has the size its data says");
        IEnumerable<string> Ids(string slot) => slot == GearArt.CordSlot ? GearArt.Cords.Keys : parts.Where(p => p.Id.StartsWith(slot + "_")).Select(p => p.Id);

        // the moving parts: shut in the barrel, open when it has bitten; wheels turn with the cord; one picture each in performance mode
        GearArt.ClawPart Part(string id) => GearArt.ClawParts[id];
        GearArt.ClawMoment wait = new(), bite = new(Flown: 0.3f, Bitten: 3f);
        Check(Ids(GearArt.HookSlot).Where(h => h != "hook_shard").All(h => Part(h).Shot(wait) != Part(h).Shot(bite)), "claw line: every hook looks another way once it has bitten");
        int Looks(string id, Func<int, GearArt.ClawMoment> at) => Enumerable.Range(0, 60).Select(k => Part(id).Shot(at(k))).Distinct().Count();
        Check(Looks("barrel_drum", k => new(Flown: k * 0.02f, Wound: k)) == 6 && Looks("barrel_drum", k => new(Time: k)) == 1 && Part("barrel_clock").Shot(new(Flown: 0f, Wound: -1f)) == Part("barrel_clock").Shot(new(Flown: 0f, Wound: 23f)),
            "claw line: a drum turns while cord runs out and stands still otherwise, a clock runs back when it is reeled in");
        Check(Looks("hook_root", k => new(Flown: 0f, Bitten: k * 0.08f)) >= 8 && Looks("barrel_cannon", k => new(Aim: k / 59f)) == 10 && Looks("hook_talon", k => new(Flown: 0f, Bitten: 1f + k)) == 1, "claw line: the stick takes root, the fuse burns down as she aims, the talon keeps its hold");
        Check(parts.All(p => Looks(p.Id, k => new(Time: k * 0.08f, Still: true)) == 1 && Looks(p.Id, k => new(Flown: k * 0.08f, Wound: k, Still: true)) == 1 && Looks(p.Id, k => new(Flown: 1f, Bitten: k * 0.08f, Wound: k, Still: true)) == 1),
            "claw line: in performance mode nothing moves by itself");

        // every handle, barrel and hook together: nothing is cut off the picture, and her window has room for it however she aims
        var bad = new List<string>();
        var room = _sprite.RigPointInWindow(rig.NearShoulder).X / BodySprite.ArtScale;
        foreach (var handle in Ids(GearArt.HandleSlot))
            foreach (var barrel in Ids(GearArt.BarrelSlot))
                foreach (var hook in Ids(GearArt.HookSlot))
                {
                    var claw = GearArt.Rigged(handle, barrel, hook, "cord_vine");
                    var (picture, grip) = claw.Still(true);
                    var used = picture.GetImage().GetUsedRect();
                    var size = (Vector2I)picture.GetSize();
                    var reach = rig.ReadyGrip(0f).DistanceTo(rig.NearShoulder) + grip.X - used.Position.X;
                    if (used.Position.X < 1 || used.Position.Y < 1 || used.End.X >= size.X || used.End.Y >= size.Y || Mathf.Abs(grip.X - claw.ToTip - used.Position.X) > 2.6f || reach > room) bad.Add($"{handle}+{barrel}+{hook} {used} of {size}, reach {reach:0} of {room:0}");
                }
        Check(bad.Count == 0, $"claw line: every mix fits its picture and her window ({bad.Count} bad: {string.Join("; ", bad.Take(3))})");
        Image Spool(string cord) => GearArt.Rigged("handle_horn", "barrel_spool", "hook_shard", cord).Still(false).Picture.GetImage();
        Check(!Spool("cord_braid").GetData().SequenceEqual(Spool("cord_candy").GetData()), "claw line: the open spool shows the cord she has");

        void Give(params string[] ids)
        {
            foreach (var id in ids)
            {
                brain.Collection.SetPerk(id, false);
                brain.SetOutfitPiece(main, id[..id.IndexOf('_')], id);
            }
        }
        Give("handle_guard", "barrel_cannon", "hook_glove", "cord_fire");
        Check(rig.Claw is { Handle.Id: "handle_guard", Barrel.Id: "barrel_cannon", Hook.Id: "hook_glove", Cord.Id: "cord_fire" }, "claw line: what the outfit has is what she carries");

        // shot at a window: the chosen hook and cord fly, the cord's pattern moves, and a change made meanwhile waits
        _body.StartOnGround();
        _body.SetWandering(false);
        _win.Position = new Vector2I(1300, GroundY);
        var high = _desk.Open(new DesktopRect(500, 260, 600, 500));
        var shot = _body.HookTo(high);
        var fuse = new HashSet<int>();
        while (rig.HookHeadOn && _body.Hooking) { if (rig.HookMode) fuse.Add(rig.Claw!.Barrel.Shot(rig.ClawMoment)); await Delay(0.01); }
        await WaitUntil(() => _body.HookLineShowing && !rig.HookHeadOn, 10);
        var flown = _body.ClawWindow?.Claw;
        Give("hook_anchor");
        var waits = rig.Claw!.Hook.Id;
        var frames = new HashSet<int>();
        var hooks = new HashSet<int>();
        while (_body.Hooking && _body.HookLineShowing) { frames.Add(_body.ClawWindow!.CordFrame); hooks.Add(rig.Claw.Hook.Shot(_body.ClawWindow.Moment)); await Delay(0.01); }
        Check(fuse.Count >= 3 && hooks.Count >= 2 && rig.ClawMoment.Bitten >= 0f, $"claw line: the fuse burns while she aims, the glove opens and grabs on the way ({fuse.Count} pictures of the cannon, {hooks.Count} of the glove)");
        Check(shot && flown is { Hook.Id: "hook_glove", Cord.Id: "cord_fire" } && frames.Count > 1 && waits == "hook_glove", $"claw line: hook and cord fly as chosen, the flame flickers, another hook waits ({shot}; {flown?.Hook.Id}; {frames.Count} frames; {waits})");
        await WaitUntil(() => _body.State == BodyController.BodyState.Perched && !_body.Pouching, 15);
        Check(_body.Perch == high, $"claw line: a longer one takes her up just the same ({_body.State})");
        _desk.Close(high);
        await WaitUntil(() => _body.IdleOnGround, 15);
        _body.DebugPouch("hook");
        await WaitUntil(() => rig.PouchHold == "hook", 8);
        Check(rig.Claw!.Hook.Id == "hook_anchor", $"claw line: the next time it comes out it has the new hook ({rig.Claw.Hook.Id})");
        await WaitUntil(() => _body.IdleOnGround && !_body.Pouching, 15);

        // a swing to either side: past the lowest point the line leans the other way, hook and device do not turn over
        foreach (var to in new[] { 1, -1 })
        {
            _win.Position = new Vector2I(to > 0 ? 200 : 1500, GroundY);
            var swung = _body.HookSwingTo(_body.CentreX + to * 1100);
            var leans = new HashSet<bool>();
            var ways = new HashSet<bool>();
            await WaitUntil(() => _body.HookLineShowing && !rig.HookHeadOn, 10);
            while (_body.HookLineShowing)
            {
                leans.Add(_body.ClawWindow!.Dir.X > 0);
                ways.Add(_body.ClawWindow.Mirrored);
                await Delay(0.01);
            }
            Check(swung && leans.Count == 2 && ways.SetEquals(new[] { to > 0 }), $"claw line: on a swing to the {(to > 0 ? "right" : "left")} the hook stays the way it was shot ({swung}; leans {leans.Count}, ways {string.Join("/", ways)})");
            await WaitUntil(() => _body.IdleOnGround && !_body.Pouching, 20);
        }
    }

    async Task TestPickaxe(Brain brain, string main)
    {
        var rig = _sprite.Swinger!;
        await WaitUntil(() => _body.IdleOnGround, 20);
        Check(GearArt.Parts.Values.All(p => new[] { p.Face, p.Under }.All(l => l == null || l.Sheet.GetWidth() == l.Size.X * p.Frames && l.Sheet.GetHeight() == l.Size.Y * p.Steps)),
            "pickaxe: every sheet has the size its data says");
        Check(GearArt.Parts.Keys.Where(k => k.StartsWith("pickl_")).All(GearArt.Sprays.ContainsKey)
            && GearArt.Sprays.Values.All(s => s.All(k => k.Arc || k.Shape is "puff" or "streak" || GearArt.BitShapes.ContainsKey(k.Shape))), "pickaxe: every left pick throws something up");

        // every pick on every shaft: the tip is on the ground when it strikes, and nowhere else
        var dig = rig.Swings["dig"];
        var bad = new List<string>();
        foreach (var shaft in GearArt.Parts.Keys.Where(k => k.StartsWith("shaft_")))
            foreach (var left in GearArt.Parts.Keys.Where(k => k.StartsWith("pickl_")))
            {
                rig.SetPick(GearArt.PutTogether(shaft, "core_gear", left, "pickr_wing"));
                rig.Hold(SwingRig.PickTool);
                foreach (var key in rig.Fitted(dig, SwingRig.PickTool).Keys)
                {
                    rig.Apply(key.Pose);
                    if (key.Hit ? Mathf.Abs(rig.StrikePoint.Y - (_sprite.FeetRow + 0.5f)) > 0.8f : rig.StrikePoint.Y > _sprite.FeetRow) bad.Add($"{shaft}+{left} at {rig.StrikePoint.Y:0.0}");
                }
            }
        rig.HoldNothing();
        Check(bad.Count == 0, $"pickaxe: every left pick on every shaft bites the ground with its tip ({string.Join("; ", bad.Take(4))})");
        Check(SwingRig.PhaseOf(dig.Keys, 0) == "lift" && dig.Keys.Select((k, i) => (k, i)).All(k => k.k.Hit == (SwingRig.PhaseOf(dig.Keys, k.i) == "strike")), "pickaxe: the strike is known by its place in the swing");

        // the picks go together: made for one side, hers for both
        foreach (var c in brain.Finds.Cosmetics.Where(c => GearArt.IsPick(c.Slot) && c.Id != GearArt.Own(c.Slot))) brain.Collection.DropPerk(c.Id);
        brain.SetCosmetic("pickr_wing", true);
        Check(brain.Collection.HasPerk("pickl_wing") && brain.WornGear(GearArt.RightSlot) == "pickr_wing" && brain.WornGear(GearArt.LeftSlot) == "pickl_crystal"
            && brain.Finds.CosmeticById("pickr_wing")!.Recipe!.SequenceEqual(brain.Finds.CosmeticById("pickl_wing")!.Recipe!), "pickaxe: a pick made for the right side is hers for the left one too, but not put there");
        brain.Collection.SetSaved("pickl_moon", true);
        brain.Collection.SetSaved("pickr_moon", true);
        Check(brain.Finds.Goals(brain.Collection).Count(g => g.Id.EndsWith("_moon")) == 1, "pickaxe: saving up for a pick on both sides asks for its things once");
        brain.Collection.SetSaved("pickl_moon", false);
        brain.Collection.SetSaved("pickr_moon", false);

        // a dig with moving parts
        void Give(string shaft, string core, string left, string right)
        {
            foreach (var id in new[] { shaft, core, left, right })
            {
                brain.Collection.SetPerk(id, false);
                brain.SetOutfitPiece(main, id[..id.IndexOf('_')], id);
            }
        }
        async Task<(HashSet<int> Frames, float Fold, float Jaw, float Hit, bool Quick, bool Ran)> Watch(Action? once = null)
        {
            await WaitUntil(() => _body.IdleOnGround, 20);
            _body.StartOnGround();
            _body.SetWandering(false);
            brain.DebugDig("common", true);
            await WaitUntil(() => rig.Look!.Visible && _sprite.Current.StartsWith("swingbody"), 15);
            var look = rig.Look!;
            var seen = (Frames: new HashSet<int>(), Fold: 0f, Jaw: 0f, Hit: 0f, Quick: false, Ran: false);
            while (_body.Digging && look.Visible && _sprite.Current.StartsWith("swingbody"))
            {
                var m = look.Now;
                seen.Frames.Add(m.Frame);
                seen = (seen.Frames, Math.Max(seen.Fold, m.Fold), Math.Max(seen.Jaw, m.Jaw), Math.Max(seen.Hit, m.Hit), seen.Quick | m.Quick, seen.Ran | look.Running);
                if (_body.DigStrikes > 0) { once?.Invoke(); once = null; }
                await Delay(0.01);
            }
            await WaitUntil(() => !_body.Digging, 30);
            return seen;
        }
        Give("shaft_pipe", "core_skull", "pickl_bolt", "pickr_wing");
        var flown = _sprite.Spray?.Flown ?? 0;
        var waits = "";
        var watched = await Watch(() =>
        {
            brain.SetOutfitPiece(main, GearArt.CoreSlot, GearArt.Own(GearArt.CoreSlot));
            waits = rig.Look!.Pick.Core.Id;
        });
        Check(watched.Ran && watched.Frames.Count > 3 && watched.Fold > 0.9f && watched.Jaw > 0.9f && watched.Hit > 0.5f && watched.Quick,
            $"pickaxe: its parts move with the swing ({watched.Frames.Count} frames, fold {watched.Fold:0.0}, jaw {watched.Jaw:0.0}, hit {watched.Hit:0.0})");
        var bits = (_sprite.Spray?.Flown ?? 0) - flown;
        var each = bits / Math.Max(1f, _body.DigStrikes);
        Check(bits >= 10 * _body.DigStrikes, $"pickaxe: lightning and sparks fly from every strike ({bits} from {_body.DigStrikes})");
        Check(!rig.Look!.Running && !rig.Look.Visible, "pickaxe: once it is away nothing runs");
        await WaitUntil(() => _sprite.Spray!.Flying == 0, 5);
        Check(_sprite.Spray!.Flying == 0 && !_sprite.Spray.IsProcessing(), "pickaxe: what flew has landed");
        Check(waits == "core_skull", $"pickaxe: another core given while she digs waits ({waits})");

        var light = Effects.Light;
        Effects.Light = true;
        flown = _sprite.Spray.Flown;
        var still = await Watch();
        var fewer = _sprite.Spray.Flown - flown;
        Check(!still.Ran && still.Frames.Count == 1 && still.Hit == 0f && fewer > 0 && fewer / Math.Max(1f, _body.DigStrikes) < each * 0.75f, $"pickaxe: performance mode shows the still picture and fewer bits ({fewer} from {_body.DigStrikes}, was {each:0.0} each)");
        Check(rig.Look!.Pick.Core.Id == GearArt.Own(GearArt.CoreSlot), $"pickaxe: the core given during the last dig is on it now ({rig.Look.Pick.Core.Id})");
        Effects.Light = light;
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
            && new[] { "bow", "string", "shaft", "core", "pickl", "pickr", "handle", "barrel", "hook", "cord", "wings" }.All(p => !window.PartTabs[p].IsVisibleInTree()) && window.ThingTabs.Values.All(t => !t.Visible), "gear tab: Outfit and Gear at the top; among the clothes no bow, string or wings");
        window.SectionTabs[CharacterWindow.GearSection].EmitSignal(BaseButton.SignalName.Pressed);
        var aiming = Side();
        Check(window.Part == GearArt.BowSlot && window.PartTabs.Where(t => t.Value.Visible).Select(t => t.Key).SequenceEqual(new[] { "bow", "string" })
            && window.ThingTabs.Keys.SequenceEqual(new[] { "bow", "pickaxe", "claw", "rod", "wings" }) && window.ThingTabs.Values.All(t => t.IsVisibleInTree()) && window.CosmeticSlots.Count == 12 && !aiming.SequenceEqual(walking) && !window.AimMoves,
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
        window.ThingTabs["pickaxe"].EmitSignal(BaseButton.SignalName.Pressed);
        Check(window.Part == GearArt.ShaftSlot && window.PartTabs.Where(t => t.Value.IsVisibleInTree()).Select(t => t.Key).SequenceEqual(GearArt.PickSlots), "gear tab: the pickaxe's tab shows its four parts and nothing of the bow");
        window.PartTabs[GearArt.LeftSlot].EmitSignal(BaseButton.SignalName.Pressed);
        window.ThingTabs["wings"].EmitSignal(BaseButton.SignalName.Pressed);
        Check(window.Part == "wings" && window.CosmeticSlots.Count == 5 && !window.PartTabs.Values.Any(t => t.IsVisibleInTree()), "gear tab: the wings are one thing, with no parts to choose from");
        window.ThingTabs["claw"].EmitSignal(BaseButton.SignalName.Pressed);
        var shooting = Side();
        var handles = window.CosmeticSlots.Count;
        window.PartTabs[GearArt.CordSlot].EmitSignal(BaseButton.SignalName.Pressed);
        window.PickCosmetic("cord_star");
        Check(handles == 9 && window.CosmeticSlots.Count == 11 && window.AimMoves && !shooting.SequenceEqual(aiming) && window.PartTabs.Where(t => t.Value.IsVisibleInTree()).Select(t => t.Key).SequenceEqual(GearArt.ClawSlots)
            && window.Trying.Contains("cord_star") && window.CosmeticText.Contains("to make it:"), $"gear tab: the claw line's four parts, and she shoots it ({handles} handles, {window.CosmeticSlots.Count} cords)");
        window.ThingTabs["rod"].EmitSignal(BaseButton.SignalName.Pressed);
        await Delay(0.1);
        var fishes = Side();
        var tabs = window.PartTabs.Where(t => t.Value.IsVisibleInTree()).Select(t => t.Key).ToArray();
        window.PickCosmetic("rod_dragon");
        window.PartTabs[GearArt.BobberSlot].EmitSignal(BaseButton.SignalName.Pressed);
        window.PickCosmetic("bobber_duck");
        await Delay(0.1);
        Check(tabs.SequenceEqual(GearArt.RodSlots) && window.CosmeticSlots.Count == 12 && window.AimMoves && !fishes.SequenceEqual(shooting) && !Side().SequenceEqual(fishes)
            && window.Trying.Contains("rod_dragon") && window.Trying.Contains("bobber_duck") && window.CosmeticText.Contains("to make it:")
            && window.ThingTabs.Values.All(t => t.GetGlobalRect().End.X <= window.Size.X), $"gear tab: the fishing rod's three parts, and she sits with it ({window.CosmeticSlots.Count} bobbers; {window.CosmeticText.Replace("\n", " ")})");
        // with wings and a halo on, every thing's tab still opens (the rod's once died on a pose the wings had no place for)
        var winged = new List<string>();
        foreach (var wings in brain.Finds.Cosmetics.Where(c => c.Slot == "wings").Select(c => c.Id))
        {
            if (_sprite.RodPreview(Array.Empty<string>(), wings, true, GearArt.Tackled("", "", "")) is { } sits && sits(0).GetSize() != Vector2.Zero) winged.Add(wings);
        }
        window.ThingTabs["wings"].EmitSignal(BaseButton.SignalName.Pressed);
        window.PickCosmetic("wings_drake");
        var opened = new List<string>();
        foreach (var (thing, tab) in window.ThingTabs)
        {
            tab.EmitSignal(BaseButton.SignalName.Pressed);
            if (window.Thing == thing && window.PartTabs[window.Part].Visible) opened.Add(thing);
        }
        window.ThingTabs["rod"].EmitSignal(BaseButton.SignalName.Pressed);
        var rodParts = window.PartTabs.Where(t => t.Value.IsVisibleInTree()).Select(t => t.Key).ToArray();
        Check(winged.Count == 5 && opened.Count == 5 && window.Trying.Contains("wings_drake") && rodParts.SequenceEqual(GearArt.RodSlots),
            $"gear tab: with wings on, every thing's tab opens ({winged.Count} wings; {string.Join(",", opened)}; {string.Join(",", rodParts)}; {string.Join(",", window.Trying)})");
        using (var file = FileAccess.Open("res://assets/ui/wings.json", FileAccess.ModeFlags.Read))
        {
            var places = Json.ParseString(file.GetAsText()).AsGodotDictionary()["anim"].AsGodotDictionary();
            var missing = places.Keys.Select(k => k.AsString()).Where(k => places[k].AsGodotArray().Count < _sprite.FrameCount(k)).ToArray();
            Check(missing.Length == 0, $"wings: a place for them in every frame of the poses that have them (short: {string.Join(",", missing)})");
        }
        window.ShowPart(GearArt.StringSlot);
        var back = window.Part;
        window.ThingTabs["pickaxe"].EmitSignal(BaseButton.SignalName.Pressed);
        await Delay(0.1);
        Check(back == GearArt.StringSlot && window.Part == GearArt.LeftSlot, $"gear tab: each thing opens on the part it was last on ({back}, {window.Part})");
        var things = window.ThingTabs["pickaxe"].GetGlobalRect();
        var row = window.PartTabs[GearArt.LeftSlot].GetGlobalRect();
        Check(row.Position.Y >= things.End.Y && window.PartTabs[GearArt.RightSlot].GetGlobalRect().End.X <= window.Size.X && window.GridHeight >= window.GridRows(1),
            $"gear tab: the parts are a row of their own under it, and fit ({things}, {row}, {window.GridHeight})");
        var digs = Side();
        window.PickCosmetic("pickl_flame");
        await Delay(0.2);
        Check(window.CosmeticSlots.Count == 16 && window.Trying.Contains("pickl_flame") && window.AimMoves && !digs.SequenceEqual(aiming) && !Side().SequenceEqual(digs) && window.CosmeticText.Contains("to make it:"),
            $"gear tab: on a part of the pickaxe she holds that, moving ({window.CosmeticSlots.Count} left picks; {window.CosmeticText.Replace("\n", " ")})");
        window.ShowPart(GearArt.StringSlot);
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
            var spray = new PickSpray();
            foreach (var pick in GearArt.Sprays.Keys)
            {
                var sheet = Image.CreateEmpty(4 * 64, 40, false, Image.Format.Rgba8);
                sheet.Fill(new Color("3d4154"));
                spray.Strike(pick, new Vector2(32, 34) * BodySprite.ArtScale);
                for (var i = 0; i < 4; i++)
                {
                    spray._Process(i == 0 ? 0.04 : 0.1);
                    spray.Paint((x, y, c) =>
                    {
                        if (x >= 0 && y >= 0 && x < 64 && y < 40) sheet.SetPixel(i * 64 + x, y, sheet.GetPixel(i * 64 + x, y).Blend(c));
                    });
                }
                spray.Clear();
                sheet.SavePng($"{dir}/spray_{pick}.png");
            }
            spray.Free();
            foreach (var (name, frame, parts) in new[] { ("own", 0, ",,,"), ("glove", 24, "handle_candy,barrel_spool,hook_glove,cord_candy"), ("fist", 0, "handle_candy,barrel_spool,hook_glove,cord_candy"),
                ("skull", 16, "handle_bone,barrel_ribs,hook_skull,cord_spine"), ("cannon", 24, "handle_iron,barrel_cannon,hook_anchor,cord_chain"), ("star", 24, "handle_guard,barrel_glass,hook_flake,cord_star"),
                ("spider0", 2, "handle_web,barrel_spider,hook_web,cord_web"), ("spider1", 16, "handle_web,barrel_spider,hook_web,cord_web"), ("spider2", 30, "handle_web,barrel_spider,hook_web,cord_web"),
                ("root", 32, "handle_vine,barrel_log,hook_root,cord_vine"), ("tooth", 30, "handle_bone,barrel_ribs,hook_tooth,cord_spine"), ("talon", 0, "handle_bronze,barrel_drum,hook_talon,cord_braid"), ("fang", 24, "handle_ring,barrel_clock,hook_fang,cord_chain") })
            {
                var p = parts.Split(',');
                _sprite.ClawPreview(Array.Empty<string>(), null, false, GearArt.Rigged(p[0], p[1], p[2], p[3]))!(frame).GetImage().SavePng($"{dir}/claw_{name}.png");
            }
            foreach (var (rod, k) in GearArt.Rods.Keys.Select((r, k) => (r, k)))
                _sprite.RodPreview(Array.Empty<string>(), null, false, GearArt.Tackled(rod, GearArt.Lines.Keys.ElementAt(k), GearArt.Bobbers.Keys.ElementAt(k)))!(5).GetImage().SavePng($"{dir}/{rod}.png");
            foreach (var part in GearArt.Rods.Keys.Concat(GearArt.Lines.Keys).Concat(GearArt.Bobbers.Keys)) GearArt.Icon(part)!.GetImage().SavePng($"{dir}/icon_{part}.png");
            foreach (var part in GearArt.ClawParts.Keys.Concat(GearArt.Cords.Keys)) GearArt.Icon(part)!.GetImage().SavePng($"{dir}/icon_{part}.png");
            foreach (var part in GearArt.Parts.Keys) GearArt.Icon(part)!.GetImage().SavePng($"{dir}/icon_{part}.png");
            foreach (var (name, frame, parts) in new[] { ("own", 0, ",,,"), ("wing", 8, "shaft_horn,core_eye,pickl_talon,pickr_wing"), ("embers", 5, "shaft_wood,core_lantern,pickl_flame,pickr_axe"),
                ("clockwork", 13, "shaft_pipe,core_gear,pickl_drill,pickr_hammer"), ("moon", 9, "shaft_gold,core_moon,pickl_moon,pickr_moon"), ("bolt", 6, "shaft_bamboo,core_skull,pickl_bolt,pickr_bolt") })
            {
                var p = parts.Split(',');
                _sprite.PickPreview(Array.Empty<string>(), null, false, GearArt.PutTogether(p[0], p[1], p[2], p[3]))!(frame).GetImage().SavePng($"{dir}/pick_{name}.png");
            }
        }
        window.Close();
        window.QueueFree();
    }
}
