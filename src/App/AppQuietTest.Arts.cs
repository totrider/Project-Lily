using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Contract;
using V2 = System.Numerics.Vector2;

namespace Lily.App;

public partial class AppQuietTest
{
    // the three stages of the sword of light: they open (the third lights up) in her hands, their beam runs, and an art's sign means something
    async Task TestArts()
    {
        _body.WanderEnabled = false;
        _body.SetWandering(false);
        var state = new ContractState { Signed = true };
        state.Choices["mischief"] = "cheeky";
        var bubble = new SpeechBubble(_win, new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom), () => Screen);
        AddChild(bubble);
        var brain = new Brain(_desk, _body, bubble, () => state, Remarks.Load()) { UrgeScale = 0 };
        AddChild(brain);
        var arts = brain.Arts;
        var ids = new[] { "buster", "speed", "jump", "cyclone", "shield", "enchant" };
        var swords = new[] { "w_light_on", "w_light_two", "w_light_true" };

        Check(ids.All(arts.All.ContainsKey) && arts.All.Count == 6 && swords.All(_body.WieldFolds) && !_body.WieldFolds("w_light_twin") && !_body.WieldFolds("w_key_gold")
            && swords.All(id => _sprite.Wielder!.Weapons[id].Light!.Value.Arts.SequenceEqual(ids) && BodySprite.Part(_sprite.Wielder.Weapons[id].Light!.Value.File) != null),
            "arts: the three stages of the sword of light have six arts, each with a sign");
        Check(_body.WieldAsleep("w_light_two") == "w_light_two_off" && BodySprite.FindPicture("w_light_two_off") != null && brain.Finds.ById("w_light_two_off") == null
            && swords.All(s => _body.WieldStance(s) == "low_guard" && _body.WieldAsleep(s) == s.Replace("_on", "") + "_off" && brain.Finds.ById(_body.WieldAsleep(s)!) == null), "arts: every stage comes out asleep, and is held low");
        DuelArtsAlone(arts);
        WornArm();

        void Reset()
        {
            _body.AbortWalk();
            _win.Position = new Vector2I(700, GroundY);
            _body.StartOnGround();
            bubble.Fade();
            _pointer = new Vector2I(40, 40);
            _desk.MoveCursor(40, 40);
        }

        // practice: shut, opening, open with the beam running, one sign before the last move, shut again
        foreach (var id in swords)
        {
            Reset();
            await Delay(0.3);
            _body.WieldSpeed = 1.5f;
            brain.DebugWield(id, "chop");
            var chance = _body.Wielding;
            await WaitUntil(() => _body.WieldHeld, 15);
            var line = _body.WeaponLine!;
            var light = line.Light;
            var shut = !light.On && line.Picture == BodySprite.FindPicture(_body.WieldAsleep(id)!);
            await WaitUntil(() => light.On, 10);
            var (steps, beams, noBeam, inside, bare) = (new HashSet<int>(), new HashSet<int>(), false, true, true);
            var closed = false;
            for (var i = 0; i < 2500 && _body.Wielding && line.Active; i++)
            {
                if (light.On)
                {
                    steps.Add(light.BodyFrame);
                    noBeam |= light.BeamFrame < 0;
                    if (light.Lit) beams.Add(light.BeamFrame);
                    bare &= line.Picture == BodySprite.FindPicture(id);
                    inside &= line.Corners().All(c => new Rect2(line.Position, line.Size).Grow(1).HasPoint(c));
                }
                else if (steps.Count > 3) closed |= line.Picture == BodySprite.FindPicture(_body.WieldAsleep(id)!);
                await Delay(0.01);
            }
            Check(chance && shut && steps.Contains(5) && steps.Count >= 4 && noBeam && beams.Count == 8 && inside && bare && closed,
                $"arts: {id} comes out shut, folds open, its beam runs all the while, and it is shut again before it goes away (steps {string.Join(" ", steps.OrderBy(s => s))}; {beams.Count} beam pictures; shut before {shut} after {closed})");
        }
        // the sun's stone, the hammer's sign, the staffs' crystal and balls: lit from the moment she has it out, one slow swell after the other, and out when it is put away
        foreach (var (id, move) in new[] { ("w_sun_sword", "heavy"), ("w_thunder_hammer", "heavy"), ("w_grey_staff", "flourish"), ("w_sky_staff", "cast"), ("w_triangle_staff", "flourish"), ("w_fire_rod", "cast"), ("w_portal_gun", "shoot"), ("w_gravity_gun", "shoot") })
        {
            Reset();
            await Delay(0.3);
            brain.DebugWield(id, move);
            await WaitUntil(() => _body.WieldHeld, 15);
            var line = _body.WeaponLine!;
            var (seen, dark, inside, fist) = (new HashSet<int>(), 0, true, _sprite.Wielder!.Weapons[id]);
            for (var i = 0; i < 2500 && _body.Wielding && line.Active; i++)
            {
                if (line.Light.Lit) seen.Add(line.Light.BeamFrame);
                else dark++;
                inside &= line.Corners().All(c => new Rect2(line.Position, line.Size).Grow(1).HasPoint(c));
                await Delay(0.01);
            }
            Check(seen.Count >= 6 && dark == 0 && inside && !line.Light.On && fist.Light is { } glow && (-glow.At - fist.Grip).Length() < 1f,
                $"{id}: its light swells and sinks all the while she holds it ({seen.Count} pictures, dark {dark}, inside {inside})");
        }
        // the saw: on her arm, still at first; she starts it and its chain runs until it is put away
        Reset();
        await Delay(0.3);
        brain.DebugWield("w_saw_hand", "saw_chop");
        await WaitUntil(() => _body.WieldHeld, 15);
        {
            var line = _body.WeaponLine!;
            var still = !line.Light.On && !_body.WieldAwake && line.Worn && _sprite.Swinger!.Worn;
            var (seen, apart) = (new HashSet<int>(), 0f);
            for (var i = 0; i < 2500 && _body.Wielding && line.Active; i++)
            {
                if (line.Light.Lit) seen.Add(line.Light.BeamFrame);
                var (fore, turn) = (_sprite.Swinger!.NearFore.Rotation, _sprite.Swinger.Current.Angle);
                if (_body.WieldHeld) apart = Math.Max(apart, Math.Abs(Mathf.AngleDifference(fore - Mathf.Pi / 2f, turn)));
                await Delay(0.01);
            }
            Check(still && seen.Count == 6 && apart < 0.01f && !line.Light.On && !_sprite.Swinger!.Worn,
                $"the saw is part of her arm, still until she starts it, then its chain runs ({seen.Count} pictures, still {still}, off her arm's line by {apart:0.000})");
        }
        Reset();
        await Delay(0.3);
        brain.DebugArt("buster", spar: false);
        var (signs, signFirst) = (new HashSet<string>(), false);
        var most = 0;
        for (var i = 0; i < 2500 && _body.Wielding; i++)
        {
            if (_body.WeaponLine is { Active: true } l && l.Light.On)
            {
                most = Math.Max(most, l.Light.Signs);
                if (l.Light.Sign != "") { signs.Add(l.Light.Sign); signFirst |= _body.WieldSwing == ""; }
            }
            await Delay(0.01);
        }
        Check(signs.SetEquals(new[] { "buster" }) && most == 1 && signFirst, $"arts: practising she shows one sign, before the move it is for ({string.Join(" ", signs)}, {most})");

        // a spar with one art: the sign shows, the pointer is knocked further than by a plain hit
        Reset();
        await Delay(0.3);
        _body.WieldSpeed = 1f;
        _pointer = new Vector2I(1000, GroundY + BodySprite.FeetY - 130);
        _desk.MoveCursor(_pointer.X, _pointer.Y);
        var hits = brain.MeleeHits;
        var said = brain.DebugArt("buster");
        var sparSigns = new HashSet<string>();
        await WaitUntil(() => _body.Wielding, 15);
        for (var i = 0; i < 3000 && _body.Wielding; i++)
        {
            if (_body.WeaponLine is { Active: true } l && l.Light.Sign != "") sparSigns.Add(l.Light.Sign);
            await Delay(0.01);
        }
        Check(sparSigns.SetEquals(new[] { "buster" }) && _body.DuelArts.Count >= 1 && _body.DuelArts.Count <= 1 + _body.DuelSwings / arts.Every && brain.MeleeHits > hits && _body.DuelArt == null,
            $"arts: in a spar the sign shows and she still hits, with plain attacks between ({said}; {_body.DuelArts.Count} arts in {_body.DuelSwings} attacks, {brain.MeleeHits - hits} hits)");
        Check(!_body.WeaponLine!.Light.On && _body.WeaponLine.BladeReach == 1f, "arts: nothing of it is left afterwards");
        Reset();
        bubble.Fade();
        brain.QueueFree();
        bubble.QueueFree();
    }

    /// <summary>A weapon worn on her arm: whatever the pose asks, her forearm is in line with it, her elbow bends the right way and nothing comes apart.</summary>
    void WornArm()
    {
        var rig = _sprite.Swinger!;
        var was = rig.Current;
        var shoulder = rig.Shoulder(3);
        rig.Worn = true;
        rig.Apply(new SwingRig.Pose(3, shoulder + new Vector2(-15, 4), 0f, 0f, true));
        var (upper, fore) = (shoulder.DistanceTo(rig.NearFore.Position), rig.NearFore.Position.DistanceTo(rig.Hand));
        var (line, joined, bends) = (0f, 0f, true);
        for (var deg = -95; deg <= 150; deg += 5)
            foreach (var at in new[] { new Vector2(-15, 4), new Vector2(7, -15), new Vector2(-8, 17), new Vector2(-21, -7), new Vector2(0, 19) })
            {
                rig.Apply(new SwingRig.Pose(3, shoulder + at, Mathf.DegToRad(deg), 0f, true));
                var elbow = rig.NearFore.Position;
                line = Math.Max(line, Math.Abs(Mathf.AngleDifference(rig.NearFore.Rotation - Mathf.Pi / 2f, Mathf.DegToRad(deg))));
                line = Math.Max(line, Math.Abs((rig.Hand - elbow).AngleTo(Vector2.Left.Rotated(Mathf.DegToRad(deg)))));
                joined = Math.Max(joined, Math.Abs(shoulder.DistanceTo(elbow) - upper) + Math.Abs(elbow.DistanceTo(rig.Hand) - fore));
                var bend = Mathf.RadToDeg((elbow - shoulder).AngleTo(rig.Hand - elbow));
                bends &= bend is > 7f and < 141f;
            }
        rig.Worn = false;
        rig.Apply(was);
        Check(line < 0.01f && joined < 0.1f && bends, $"a worn weapon is in line with her forearm in every pose, her elbow bends like an elbow ({line:0.000}, {joined:0.00}, {bends})");
    }

    /// <summary>The choice of an art and what it does, without the engine: each kind of pointer calls for its own.</summary>
    void DuelArtsAlone(SwordArts arts)
    {
        const float ground = 1000f, dt = 1f / 90f;
        (List<string> Used, int Swings, int Repelled, float Peak, int Spins) Fight(int seed, Func<float, Duel, V2> at, bool hits, string only = "", SwordArts? with = null)
        {
            var rng = new Random(seed * 7 + 3);
            var duel = new Duel(new Duel.Spec(204f, 66f, 0.3f, false, 2600f, 330f, 520f, 120f, true, true, 8, 14f, 15f, 70f, 8f, 50f, 0f, 0f, 1920f, ground),
                new V2(500f, ground - 70f), true, () => (float)rng.NextDouble()) { Arts = with, OnlyArt = only };
            var used = new List<string>();
            var (repelled, peak, spins, hit) = (0, 0f, 0, -1);
            for (var t = 0f; !duel.Done && t < 24f; t += dt)
            {
                duel.Step(dt, at(t, duel));
                if (duel.ArtBegan) used.Add(duel.Art!.Id);
                if (duel.Repelled) repelled++;
                if (duel.Started && duel.Art?.Id == "cyclone" && duel.Move == Duel.Kind.Spin) spins++;
                peak = Math.Max(peak, duel.Up);
                if (hits && duel.Now == Duel.Phase.Strike && hit != duel.Swings) { hit = duel.Swings; duel.Hit(); }
            }
            return (used, duel.Swings, repelled, peak, spins);
        }
        bool Mostly(string art, Func<float, Duel, V2> at, bool hits, out string said)
        {
            var all = Enumerable.Range(0, 12).Select(s => Fight(s, at, hits, with: arts)).ToList();
            said = string.Join(" ", all.SelectMany(a => a.Used).GroupBy(a => a).Select(g => $"{g.Key} {g.Count()}"));
            return all.Count(a => a.Used.Contains(art)) >= 8 && all.All(a => a.Used.Count <= 1 + a.Swings / arts.Every);
        }
        var still = Mostly("buster", (_, _) => new V2(900f, ground - 120f), true, out var a);
        var high = Mostly("jump", (_, _) => new V2(700f, 300f), true, out var b);
        var round = Mostly("cyclone", (t, d) => d.C + new V2(-150f * (d.Right ? 1f : -1f) * MathF.Sign(MathF.Sin(t * 5f)), -20f), true, out var c);
        var missed = Mostly("enchant", (_, _) => new V2(900f, ground - 120f), false, out var e);
        var darting = Mostly("speed", (t, _) => new V2(850f + MathF.Sin(t * 5f) * 160f, ground - 130f), false, out var f);
        Check(still && high && round && missed && darting, $"arts: a pointer that rests calls for Buster ({still}: {a}), one high up for Jump ({high}: {b}), one that is behind her for Cyclone ({round}: {c}), "
            + $"misses for Enchant ({missed}: {e}), a darting one for Speed ({darting}: {f}), and never more than one in {arts.Every} attacks");
        // it rushes in from the side again and again
        var rush = Enumerable.Range(0, 12).Select(s => Fight(s, (t, d) => new V2(d.C.X + 700f - 1500f * (t % 0.5f), ground - 120f), true, with: arts)).ToList();
        Check(rush.Count(r => r.Repelled > 0 && r.Used.Contains("shield")) >= 8, $"arts: one that rushes at her is thrown back ({rush.Sum(r => r.Repelled)} times in 12 fights)");
        var none = Fight(1, (_, _) => new V2(900f, ground - 120f), true);
        Check(none.Used.Count == 0 && none.Swings == 8, "arts: a sword without arts fights as before");
        var spin = Enumerable.Range(0, 6).Select(s => Fight(s, (_, _) => new V2(900f, ground - 300f), true, "cyclone", arts)).ToList();
        Check(spin.All(s => s.Used.All(u => u == "cyclone")) && spin.Sum(s => s.Spins) >= 6, $"arts: Cyclone is a spin ({spin.Sum(s => s.Spins)} of {spin.Sum(s => s.Used.Count)})");
    }
}
