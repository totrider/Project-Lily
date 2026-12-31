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
    // the dragon standard's own move: planted, it stands by itself with its banner waving while she cheers beside it
    async Task TestStandard()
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
        const string id = "w_roman_standard";

        async Task Reset()
        {
            _body.AbortWalk();
            await WaitUntil(() => _body.State == BodyController.BodyState.Ground, 5);
            _win.Position = new Vector2I(900, GroundY);
            _body.StartOnGround();
            bubble.Fade();
            await Delay(0.3);
        }

        await Reset();
        Check(_body.WieldAttacks(id).Contains("plant_wave") && brain.Finds.All.Count(f => _body.WieldAttacks(f.Id).Contains("plant_wave")) == 1, "only the standard is planted");
        var said = brain.DebugWield(id, "plant_wave");
        await WaitUntil(() => _body.WieldStrikes == 1, 10);
        var pole = _body.WeaponLine!;
        await Delay(0.05);
        var (foot, dust, ground) = (pole.Foot, pole.Dust, _win.Position.Y + BodySprite.FeetY);
        Check(_body.WieldSwing == "plant_wave" && Math.Abs(foot.Y - ground) <= 10 && dust > 0, $"its foot goes into the ground, with dust ({said}; foot {foot.Y:0}, ground {ground}, {dust} puffs)");
        await WaitUntil(() => pole.Stuck != null, 5);
        var (at, x0) = (pole.Foot, _body.CentreX);
        var (drift, away, inside, rows, frames) = (0f, 0, true, new System.Collections.Generic.HashSet<int>(), new System.Collections.Generic.HashSet<int>());
        for (var i = 0; i < 3000 && pole.Stuck != null; i++)
        {
            drift = Math.Max(drift, pole.Foot.DistanceTo(at));
            away = Math.Max(away, Math.Abs(_body.CentreX - x0));
            var box = new Rect2(pole.Position, pole.Size).Grow(1);
            inside &= pole.Corners().All(box.HasPoint);
            rows.Add(pole.Wave);
            frames.Add(pole.WaveFrame);
            await Delay(0.01);
        }
        Check(drift <= 4 && away >= 10 * BodySprite.ArtScale && inside, $"it stands still by itself while she hops back from it (moved {drift:0.0} px, she {away} px, inside its window {inside})");
        Check(rows.SetEquals(new[] { 1, 2 }) && frames.Count == 8 && !frames.Contains(-1), $"its banner waves, a gust first and then a breeze ({string.Join(",", rows)}; {frames.Count} pictures)");
        await WaitUntil(() => _body.WieldSwing == "", 5);
        Check(pole.Stuck == null && pole.WaveFrame == -1 && pole.Picture == BodySprite.FindPicture(id) && _body.Wielding && Math.Abs(_win.Position.X - 900) <= 2 * BodySprite.ArtScale,
            $"she pulls it out again and stands where she stood ({_win.Position.X})");
        await WaitUntil(() => !_body.Wielding, 15);
        Check(_body.IdleOnGround && !pole.Active, "and puts it away");

        // picked up beside it: it is gone, and nothing is left for the next weapon
        await Reset();
        brain.DebugWield(id, "plant_wave");
        await WaitUntil(() => pole.Stuck != null, 10);
        _body.BeginCarry();
        Check(!pole.Active && pole.Stuck == null && pole.Wave == 0 && !_body.Wielding, "a grab while it stands puts it away at once");
        _body.EndCarry();
        await Reset();
        brain.DebugWield("w_slab_sword", "heavy");
        await WaitUntil(() => _body.WieldStrikes == 1, 10);
        Check(pole.Stuck == null && pole.WaveFrame == -1 && pole.Picture == BodySprite.FindPicture("w_slab_sword"), "the next weapon has no banner");
        await Reset();

        // in practice it is the end of the show, never an attack
        var ends = 0;
        foreach (var chance in new[] { 0f, 1f })
        {
            brain.PlantChance = chance;
            for (var i = 0; i < 6; i++)
            {
                var plan = brain.DebugWield(id);
                if (plan.Contains("plant_wave")) ends += plan.EndsWith("plant_wave)") && chance > 0 ? 1 : 100;
                await Reset();
            }
        }
        Check(ends == 6, $"practice ends with it when the dice say so ({ends})");
        brain.QueueFree();
        bubble.QueueFree();
        await Delay(0.2);
    }
}
