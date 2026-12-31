using System;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // a pointer in the way of her practising is caught by the blade or the dart (only where mischief is allowed)
    async Task TestStray()
    {
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        var state = new ContractState { Signed = true };
        state.Choices["mischief"] = "cheeky";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0 };
        AddChild(brain);
        _body.WieldSpeed = 2;

        // one practice go; with inTheWay the pointer is kept on the blade (or in front of the gun) while she does it
        async Task<int> Practise(string weapon, string move, bool inTheWay)
        {
            _body.AbortWalk();
            _win.Position = new Vector2I(700, GroundY);
            _body.StartOnGround();
            _pointer = new Vector2I(40, 40);
            _desk.MoveCursor(40, 40);
            await Delay(0.3);
            bubble.Fade();
            var before = brain.StrayHits;
            brain.DebugWield(weapon, move);
            for (var i = 0; i < 3000 && _body.Wielding; i++)
            {
                await Delay(0.01);
                if (!inTheWay || !_body.WieldReady || _body.WeaponLine is not { Active: true } line) continue;
                var at = line.Edge.Fist.Lerp(line.Edge.Tip, 0.7f);
                if (_sprite.Wielder!.Weapons[weapon].Muzzle is { } muzzle)      // a gun: a little way out from its muzzle
                {
                    var shot = line.MuzzleNow(muzzle);
                    at = shot.At + shot.Dir * 50f;                  // (close: a dart sags further on)
                }
                if (_body.ShotInFlight is { } flying) at = flying.At + flying.Dir * 24f;      // (it has left: right in front of it, the wand has moved on)
                if (brain.StrayHits > before) continue;                         // (once caught, leave it where it was knocked)
                _pointer = new Vector2I((int)at.X, (int)at.Y);
                _desk.MoveCursor(_pointer.X, _pointer.Y);
            }
            await Delay(0.6);
            return brain.StrayHits - before;
        }

        // the special wands: each spell does its own thing to a pointer in its way, and the mended one its own thing to itself
        async Task SpecialWands()
        {
            WandSpells.Always = "own";
            foreach (var spell in WandSpells.All.Values)
            {
                var (flew, held, grabbed) = ("", false, false);
                var looking = true;
                async void Look()
                {
                    while (looking)
                    {
                        if (_body.SpellsInFlight is { Length: > 0 } all) flew = all[0];
                        held |= brain.PointerStuck;
                        grabbed |= _desk.CursorGrab;
                        await Delay(0.005);
                    }
                }
                Look();
                var got = await Practise(spell.Weapon, "wand_flick", true);
                for (var i = 0; i < 3 && got == 0; i++) got = await Practise(spell.Weapon, "wand_flick", true);      // (as with the foam gun below)
                for (var i = 0; i < 300 && brain.PointerStuck; i++) await Delay(0.01);
                looking = false;
                Check(got == 1 && brain.LastSpellHit == spell.Hit && flew == spell.Look && held == (spell.Hit is "hold" or "chase") && grabbed == held && !_desk.CursorGrab,
                    $"special wands: {spell.Weapon} sends its {spell.Look}, which does '{spell.Hit}' to the pointer and lets go of it ({got}; {flew}; {brain.LastSpellHit}; held {held}; hook {grabbed}, now {_desk.CursorGrab})");
            }
            // a click frees it from the vine at once
            var freed = false;
            var watch = true;
            async void Click()
            {
                while (watch)
                {
                    if (brain.PointerStuck) { _desk.UserTakesCursorBack(); freed = !brain.PointerStuck; return; }
                    await Delay(0.005);
                }
            }
            Click();
            for (var i = 0; i < 2 && !freed; i++) await Practise("w_vine_wand", "wand_flick", true);
            watch = false;
            Check(freed && !_desk.CursorGrab, $"special wands: a click frees the pointer from the vine at once ({freed})");
            // in a spar the elder wand's light is aimed, and bends after the pointer: sent well wide of it, it comes round to it; without the bend it flies past
            foreach (var homing in new[] { true, false })
            {
                var dart = new DartWindow { Wand = WandSpells.Of("w_elder_wand"), Homing = homing };
                var landed = false;
                AddChild(dart);
                dart.Prepare(new Vector2I(700, 500));
                for (var i = 0; i < 100 && !dart.Launch(new Vector2(700, 500), Vector2.Right.Rotated(0.7f), new Rect2(0, 0, 1900, 1000), () => new Vector2(1300, 480), 14f, (_, _) => landed = true, DartWindow.Ammo.Spell); i++) await Delay(0.02);
                for (var i = 0; i < 200 && dart.Busy; i++) await Delay(0.02);
                Check(landed == homing, $"special wands: the elder wand's light {(homing ? "bends to a pointer off its way" : "flies straight in practice")} ({landed})");
                dart.QueueFree();
            }
            foreach (var kind in new[] { "back", "puff", "eats", "borrow" })
            {
                WandSpells.Always = kind;
                var got = await Practise(kind == "eats" ? "w_mint_wand" : "w_mended_wand", "wand_flick", false);
                Check(got == 0 && _body.LastMisfire == kind, $"special wands: a misfire, '{kind}' ({got}; {_body.LastMisfire})");
            }
            WandSpells.Always = null;
        }

        var hits = await Practise("w_key_gold", "front_chop", true);
        Check(hits == 1 && _desk.Cursor != (_pointer.X, _pointer.Y) && brain.LastStrayLine.Length > 0,
            $"practice: a pointer in the way of a cut is caught once and knocked aside ({hits}; \"{brain.LastStrayLine}\"; cursor {_pointer} -> {_desk.Cursor})");
        hits = await Practise("w_key_gold", "front_chop", false);
        Check(hits == 0, $"practice: a pointer out of the way is left alone ({hits})");
        // the flail: what hits is its beads, not the rod: the line that is tested starts at the rod's end and is as long as they are
        var (rodless, longest) = (true, 0f);
        _body.WieldSwung = line =>
        {
            longest = Math.Max(longest, line.Edge.Fist.DistanceTo(line.Edge.Tip));
            rodless &= line.Edge.Fist.DistanceTo(_body.WieldShoulder) > 20f && line.Edge.Fist.DistanceTo(line.Edge.Tip) <= line.Chain.Reach + 1f;
        };
        hits = await Practise("w_egyptian_flail", "flail_lash", true);
        _body.WieldSwung = null;
        Check(hits == 1 && rodless && longest > 10f, $"practice: the flail's beads catch a pointer, not its rod ({hits}; beads {longest:0} px)");
        hits = await Practise("w_egyptian_flail", "flail_whirl", false);
        Check(hits == 0, $"practice: the flail leaves a pointer elsewhere alone ({hits})");
        // the anvil on its chain: it does the hitting too, comes down on the ground in a cloud of dust, and does not go through it
        hits = await Practise("w_dwarven_flail", "anvil_swing", true);
        Check(hits == 1, $"practice: the chained anvil catches a pointer ({hits})");
        var (deepest, dust) = (-1e9f, 0);
        var watching = true;
        async void Watch()
        {
            while (watching)
            {
                await Delay(0.01);
                if (_body.WeaponLine is not { Active: true } w || !_body.WieldReady) continue;
                deepest = Math.Max(deepest, w.Position.Y + w.Chain.Bottom.Y - (_win.Position.Y + BodySprite.FeetY));
                dust = Math.Max(dust, w.Dust);
            }
        }
        Watch();
        _body.WieldSpeed = 1;                       // (her own pace: hurried, the anvil is still on its way down when she lifts it again)
        hits = await Practise("w_dwarven_flail", "anvil_drop", false);
        _body.WieldSpeed = 2;
        watching = false;
        Check(hits == 0 && dust > 0 && deepest is > -14f and < 3f, $"practice: the anvil lands on the ground, not in it, and raises dust ({deepest:0.0} px below the ground at most; {dust} puffs)");
        // the willow whip: its branch does the hitting, far out from the handle, and lies down along the ground instead of going through it
        (longest, deepest) = (0f, -1e9f);
        watching = true;
        _body.WieldSwung = line => longest = Math.Max(longest, line.Edge.Fist.DistanceTo(line.Edge.Tip));
        Watch();
        hits = await Practise("w_elven_flail", "lash_crack", true);
        watching = false;
        _body.WieldSwung = null;
        Check(hits == 1 && longest > 50f && deepest < 3f, $"practice: the willow whip's branch catches a pointer ({hits}; {longest:0} px long; {deepest:0.0} px below the ground at most)");
        hits = await Practise("w_elven_flail", "lash_flick", false);
        Check(hits == 0, $"practice: the willow whip leaves a pointer elsewhere alone ({hits})");
        // the drone on a lead: it flies out on its cable and does the hitting
        (longest, deepest) = (0f, -1e9f);
        watching = true;
        _body.WieldSwung = line => longest = Math.Max(longest, line.Edge.Fist.DistanceTo(line.Edge.Tip));
        Watch();
        hits = await Practise("w_scifi_flail", "drone_send", true);
        watching = false;
        _body.WieldSwung = null;
        Check(hits == 1 && longest > 50f && deepest < 3f, $"practice: the drone on its lead bumps a pointer ({hits}; {longest:0} px long; {deepest:0.0} px below the ground at most)");
        hits = await Practise("w_scifi_flail", "drone_send", false);
        Check(hits == 0, $"practice: the drone leaves a pointer elsewhere alone ({hits})");
        await SpecialWands();
        hits = await Practise("w_foam_pistol", "shoot", true);
        if (hits == 0) hits = await Practise("w_foam_pistol", "shoot", true);      // (on a busy machine the pointer is now and then put in place too late for the dart)
        Check(hits == 1, $"practice: a stray dart catches a pointer in front of the gun ({hits}; darts landed {_body.DartsLanded}; pointer {_pointer}, she at {_body.CentreX}, shoulder {_body.WieldShoulder})");
        hits = await Practise("w_foam_pistol", "shoot", false);
        Check(hits == 0, $"practice: a dart is not aimed at a pointer elsewhere ({hits})");
        state.Choices["mischief"] = "angelic";
        hits = await Practise("w_key_gold", "front_chop", true);
        hits += await Practise("w_foam_pistol", "shoot", true);
        Check(hits == 0 && _desk.Cursor == (_pointer.X, _pointer.Y), $"practice: angelic never touches the pointer ({hits})");

        _body.WieldSpeed = 1;
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.3);
        _body.AbortWalk();
        _win.Position = new Vector2I(700, GroundY);
        _body.StartOnGround();
    }
}
