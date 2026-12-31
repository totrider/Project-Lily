using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;

namespace Lily.App;

public partial class AppQuietTest
{
    // the living sword's eye: shut as it comes out, awake in her hands, about and at the pointer, blinking, wide during a swing, shut as it goes away
    async Task TestLivingEye()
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
        const string sword = "w_evil_sword";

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

        Check(WeaponEye.LookToward(new Vector2(-9, 0)) == 1 && WeaponEye.LookToward(new Vector2(0, 9)) == 3 && WeaponEye.LookToward(new Vector2(9, 0)) == 5
            && WeaponEye.LookToward(new Vector2(0, -9)) == 7 && WeaponEye.LookToward(new Vector2(-9, -9)) == 8, "living eye: it knows which way is which");

        await Reset();
        brain.DebugWield(sword, "heavy");
        await WaitUntil(() => _body.WeaponLine is { Active: true }, 10);
        var line = _body.WeaponLine!;
        var eye = line.Eye;
        var (early, wide, wrong, watched) = (0, 0, 0, 0);
        var (looks, lids, last) = (new HashSet<int>(), new HashSet<WeaponEye.Lids>(), WeaponEye.Lids.Open);
        for (var i = 0; i < 40000 && _body.Wielding && line.Active; i++)
        {
            if (line.Alpha < 0.9f && eye.Lid is WeaponEye.Lids.Open or WeaponEye.Lids.Wide) early++;
            if (eye.Lid == WeaponEye.Lids.Wide) { wide++; if (eye.Look != 1) wrong++; }
            looks.Add(eye.Look);
            lids.Add(eye.Lid);
            if (eye.Watching) watched++;
            last = eye.Lid;
            await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);      // (every frame: the way back is short)
        }
        Check(early <= 1 && last is WeaponEye.Lids.Shut or WeaponEye.Lids.Half, $"living eye: it is shut while the sword comes out and goes away (open {early} times, last {last})");
        Check(looks.Count >= 3 && watched > 0 && lids.Contains(WeaponEye.Lids.Open), $"living eye: awake in her hands it looks about ({looks.Count} ways), and at the pointer for a while");
        Check(wide > 0 && wrong == 0, $"living eye: it flies open along the blade in a fast swing ({wide})");
        Check(!eye.Visible && !eye.IsProcessing(), "living eye: put away, it has stopped");

        // in a fight it never lets the pointer go, and it blinks
        await Reset();
        _pointer = new Vector2I(1000, GroundY + BodySprite.FeetY - 120);
        brain.DebugMelee(sword);
        await WaitUntil(() => _body.WeaponLine is { Active: true } l && l.Eye.Lid == WeaponEye.Lids.Open, 15);
        var (right, off) = (0, 0);
        for (var i = 0; i < 1500 && line.Active && (eye.Blinks == 0 || right < 20); i++)
        {
            await Delay(0.01);
            if (!line.Active || eye.Lid != WeaponEye.Lids.Open) continue;
            var place = eye.GlobalTransform;
            var gap = (Vector2)_pointer - (Vector2)line.Position - place * (eye.RegionRect.Size / 2f);
            var turn = Mathf.PosMod(WeaponEye.LookToward(place.AffineInverse().BasisXform(gap)) - eye.Look, 8);
            if (eye.Look == 0 || turn is 0 or 1 or 7) right++; else off++;         // (one step off: the sword turned since)
        }
        Check(eye.Hunting && right >= 20 && off <= right / 10, $"living eye: in a fight it follows the pointer ({right} right, {off} off)");
        Check(eye.Blinks > 0, $"living eye: it blinks ({eye.Blinks})");
        _body.BeginCarry();
        Check(!line.Active && !eye.Visible && !eye.IsProcessing(), "living eye: picked up, it is gone at once");
        _body.EndCarry();

        // no other weapon has one
        await Reset();
        brain.DebugWield("w_slab_sword");
        await WaitUntil(() => _body.WeaponLine is { Active: true, Alpha: > 0.99f }, 10);
        Check(!eye.Visible, "living eye: the next weapon has none");
        _body.AbortWalk();
        brain.QueueFree();
        bubble.QueueFree();
    }
}
