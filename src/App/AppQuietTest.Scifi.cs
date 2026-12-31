using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // the sci-fi set's own tricks: its lights wake in her hands, the hammer's rockets burn while she swings it, the laser pointer's dot is run after
    async Task TestScifi()
    {
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        var state = new ContractState { Signed = true };
        state.Choices["mischief"] = "cheeky";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0 };
        AddChild(brain);
        _body.WieldSpeed = 1;

        async Task Reset()
        {
            _body.AbortWalk();
            await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);
            _win.Position = new Vector2I(700, GroundY);
            _body.StartOnGround();
            _pointer = new Vector2I(40, 40);
            _desk.MoveCursor(40, 40);
            bubble.Fade();
            await Delay(0.3);
        }

        var dark = brain.Finds.All.Where(f => f.Id.StartsWith("w_scifi_") && _body.WieldAsleep(f.Id) != null).ToList();
        Check(dark.Count == 11 && dark.All(f => _body.WieldAsleep(f.Id) == f.Id + "_off" && BodySprite.FindPicture(f.Id + "_off") != null && brain.Finds.ById(f.Id + "_off") == null),
            $"sci-fi: all but the drone and the shield have a picture switched off, which is no find ({dark.Count})");

        // its lights: dark as it comes out, lit in her hands, dark again before it goes away
        foreach (var id in new[] { "w_scifi_longsword", "w_scifi_staff" })
        {
            await Reset();
            brain.DebugWield(id);
            await WaitUntil(() => _body.WeaponLine is { Active: true }, 10);
            var line = _body.WeaponLine!;
            var before = line.Picture == BodySprite.FindPicture(id + "_off") && !_body.WieldAwake;
            await WaitUntil(() => _body.WieldAwake, 10);
            var lit = line.Picture == BodySprite.FindPicture(id);
            await WaitUntil(() => _body.WieldStrikes >= 1, 15);
            lit &= line.Picture == BodySprite.FindPicture(id);
            var after = false;
            for (var i = 0; i < 3000 && _body.Wielding; i++)
            {
                after |= _body.WieldStrikes >= 1 && line.Active && !_body.WieldAwake && line.Picture == BodySprite.FindPicture(id + "_off");
                await Delay(0.01);
            }
            Check(before && lit && after, $"sci-fi: {id} comes out dark, lights up in her hands and is switched off again (dark {before}, lit {lit}, off {after})");
        }

        // the hammer: a flame only while it goes fast, dying down after it, and never at rest
        await Reset();
        const string hammer = "w_scifi_hammer";
        brain.DebugWield(hammer, "heavy");
        await WaitUntil(() => _body.WeaponLine is { Active: true }, 10);
        var tool = _body.WeaponLine!;
        var (burning, dying, cold, wrong, flickers) = (0, 0, 0, 0, new System.Collections.Generic.HashSet<int>());
        for (var i = 0; i < 3000 && _body.Wielding && tool.Active; i++)
        {
            if (tool.Wave == 1) { burning++; flickers.Add(tool.WaveFrame); if (!_body.WieldAwake) wrong++; }
            else if (tool.Wave == 2) { dying++; if (burning == 0) wrong++; }
            else { cold++; if (tool.TrailOn && burning > 0 && tool.WaveFrame >= 0) wrong++; }
            if (!_body.WieldReady && tool.Wave == 1) wrong++;
            await Delay(0.005);
        }
        Check(burning > 0 && dying > 0 && cold > burning && wrong == 0 && flickers.Count >= 2,
            $"sci-fi: the hammer's rockets burn while she swings it, die down and are out before and after ({burning} burning, {dying} dying, {cold} out, {flickers.Count} flickers, {wrong} wrong)");
        await Reset();
        brain.DebugWield("w_slab_sword", "heavy");
        await WaitUntil(() => _body.WieldStrikes == 1, 10);
        Check(tool.Wave == 0 && tool.WaveFrame == -1 && tool.Picture == BodySprite.FindPicture("w_slab_sword"), "sci-fi: the next weapon has no flames");
        // in a fight as well
        await Reset();
        _pointer = new Vector2I(1000, GroundY + BodySprite.FeetY - 120);
        brain.DebugMelee(hammer);
        var fought = false;
        for (var i = 0; i < 2500 && !fought; i++) { fought = _body.WeaponLine is { Active: true, Wave: 1, WaveFrame: >= 0 }; await Delay(0.01); }
        Check(fought, "sci-fi: they burn in a fight too");
        _body.BeginCarry();
        Check(!tool.Active && tool.Wave == 0, "sci-fi: picked up, it is all put away");
        _body.EndCarry();
        await Reset();

        // the laser pointer: the dot lands on the pointer, runs off, and the pointer runs after it; one dot at a time
        async Task<bool> Caught(string move)
        {
            for (var tries = 0; tries < 4; tries++)
            {
                await Reset();
                brain.DebugWield("w_scifi_wand", move);
                for (var i = 0; i < 2000 && _body.Wielding; i++)
                {
                    if (brain.PointerStuck) return true;
                    if (_body.WieldReady && _body.WeaponLine is { Active: true } wand && _sprite.Wielder!.Weapons["w_scifi_wand"].Muzzle is { } muzzle)
                    {
                        var shot = wand.MuzzleNow(muzzle);
                        var at = _body.ShotInFlight is { } flying ? flying.At + flying.Dir * 24f : shot.At + shot.Dir * 50f;
                        _pointer = new Vector2I((int)at.X, (int)at.Y);
                        _desk.MoveCursor(_pointer.X, _pointer.Y);
                    }
                    await Delay(0.005);
                }
            }
            return false;
        }
        var got = await Caught("wand_patter");
        var start = new Vector2(_desk.Cursor.X, _desk.Cursor.Y);
        var (ran, chased, most, behind, last) = (0f, 0f, 0, 0f, _body.DotAt);
        for (var i = 0; i < 600 && brain.PointerStuck; i++)
        {
            most = Math.Max(most, _body.DotsLit);
            var cursor = new Vector2(_desk.Cursor.X, _desk.Cursor.Y);
            chased = Math.Max(chased, cursor.DistanceTo(start));
            if (_body.DotAt is { } dot)
            {
                if (last is { } was && was.DistanceTo(dot) < 60f) ran += was.DistanceTo(dot);
                behind = Math.Max(behind, cursor.DistanceTo(dot));
                last = dot;
            }
            await Delay(0.005);
        }
        Check(got && brain.LastSpellHit == "chase" && ran > 100f && chased > 25f && most == 1 && behind < 600f && !_desk.CursorGrab,
            $"sci-fi: the red dot runs off with the pointer after it, and lets it go ({got}; {brain.LastSpellHit}; dot {ran:0} px, pointer {chased:0} px away, at most {behind:0} behind, {most} dot at once, hook {_desk.CursorGrab})");
        // a click puts it out
        got = await Caught("wand_flick");
        await Delay(0.2);
        var there = _body.DotAt != null;
        _desk.UserTakesCursorBack();
        Check(got && there && !brain.PointerStuck && !_desk.CursorGrab && _body.DotAt == null, $"sci-fi: a click frees the pointer and the dot goes out at once ({got}, {there}, {brain.PointerStuck}, {_body.DotAt})");
        // with nothing in its way it lands at the edge of the screen and fidgets there
        await Reset();
        brain.DebugWield("w_scifi_wand", "wand_flick");
        await WaitUntil(() => _body.DotAt != null, 15);
        var (home, far, inside) = (_body.DotAt ?? default, 0f, true);
        for (var i = 0; i < 400 && _body.DotAt is { } dot; i++) { far = Math.Max(far, dot.DistanceTo(home)); inside &= _body.UsableRect().Grow(2).HasPoint((Vector2I)dot); await Delay(0.01); }
        Check(far > 2f && far < 45f * BodySprite.ArtScale && inside && !brain.PointerStuck, $"sci-fi: in practice the dot fidgets about where it lands ({far:0} px, on the screen {inside})");
        await WaitUntil(() => !_body.Wielding, 15);

        _body.WieldSpeed = 1;
        brain.QueueFree();
        bubble.QueueFree();
    }
}
