using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// The dragon oven and the heart waffle iron. Oven: the things land on her peel and are dough, she slides it into the dragon's
// mouth, waits with the peel in her hand and sniffs while it browns, then fetches it out, steaming. Iron: batter in, clamped shut
// over the fire, opened for a look (too pale, shut again) until it is golden. What the dish is and what she says is the caller's
// (Brain.Oven.cs, Brain.Cooking.cs).
public partial class BodyController
{
    /// <summary>The oven's pictures (Art/Pipeline/lily_dragon_oven.py): burning (8 frames), the part of it in front of the peel (8 too),
    /// what lies in its mouth raw and done (4 equal cells), the peel empty, with it raw and with it done, steam (4), her closed fist.</summary>
    public sealed record OvenKit(IReadOnlyList<Texture2D> Behind, IReadOnlyList<Texture2D> Front, Texture2D Raw, Texture2D Done,
        Texture2D Peel, Texture2D PeelRaw, Texture2D PeelDone, IReadOnlyList<Texture2D> Steam, Texture2D Fist);

    /// <summary>The iron open and empty, with batter, not done yet, golden, and shut; her closed fist.</summary>
    public sealed record IronKit(Texture2D Open, Texture2D Raw, Texture2D Pale, Texture2D Done, Texture2D Shut, Texture2D Fist);

    /// <summary>What she is doing at the oven or with the iron: "" (not at it, or filling it), "in", "bake", "out"; "shut", "peek", "done".</summary>
    public string BakeStage { get; private set; } = "";

    // frame px, facing left: the oven's middle and its last row; where her hand is with the peel's blade in the mouth and before it
    const float OvenX = 16.5f, OvenGround = 122f, PeelEnd = 42f, PeelWait = 28f;
    static readonly SwingRig.Pose PeelIn = new(CookFrame, new Vector2(58, 94), -0.34f, 0f, true);
    static readonly SwingRig.Pose PeelOut = new(CookFrame, new Vector2(77, 95), -0.12f, 0f, true);
    static readonly SwingRig.Pose PeelRest = new(CookFrame, new Vector2(58, 90), 1.25f, 0f, true);
    static readonly SwingRig.Pose PeelSniff = new(CookFrame, new Vector2(55, 86), 1.12f, 0f, true);
    static readonly Vector2 PeelFood = new(7, 7), IronGrip = new(30, 21), IronPlate = new(9.5f, 21), IronLid = new(43, 73);
    const float IronFireX = 23f;

    /// <summary>The steps of one go at cooking, one after the other; each is skipped once the go is over or cut short.</summary>
    sealed class CookSteps
    {
        readonly BodyController _body;
        readonly CookPlan _plan;
        readonly bool _right;
        readonly float _speed;

        public CookSteps(BodyController body, CookPlan plan, bool right, float speed)
        {
            (_body, _plan, _right, _speed) = (body, plan, right, speed);
            Pocket = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - 70f * K);
        }

        public Vector2 Pocket { get; }
        public bool Live => _body._cooking && _body._cook == _plan;
        public void Begin() => _body._tween = _body.CreateTween();
        public void Do(Action what) => _body._tween!.TweenCallback(Callable.From(() => { if (Live) what(); }));
        public void Wait(double seconds) => _body._tween!.TweenInterval(seconds / _speed);
        public void During(double seconds, Action<float> what) =>
            _body._tween!.TweenMethod(Callable.From<float>(f => { if (Live) what(f); }), 0f, 1f, seconds / _speed);
        public void Move(SwingRig.Pose a, SwingRig.Pose b, double seconds, string ease) => During(seconds, f => _body._sprite.ShowSwing(SwingRig.Blend(a, b, f, ease)));

        /// <summary>A point of her frame (drawn facing left) in the window, whichever way she faces.</summary>
        public Vector2 At(Vector2 frame)
        {
            var w = BodySprite.FrameToWindow(frame);
            return _right ? new Vector2(BodySprite.WindowSize.X - w.X, w.Y) : w;
        }

        /// <summary>Everything that goes in flies out of her pouch, one by one.</summary>
        public void Feed(Func<Vector2> to, Action<bool> landed)
        {
            for (var i = 0; i < _plan.Feed.Count; i++)
            {
                var (picture, last) = (_plan.Feed[i], i + 1 == _plan.Feed.Count);
                During(0.42, f => _body._sprite.MoveFeed(picture, Pocket.Lerp(to(), f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 30f * K), 0.7f));
                Do(() => { _body._sprite.MoveFeed(null, to()); _body._sprite.Chips(to(), 2); landed(last); });
                Wait(0.12);
            }
        }

        /// <summary>Runs <paramref name="show"/> with the number of the picture for as long as the fire burns.</summary>
        public void Burn(Action<int> show)
        {
            var frame = 0;
            _body._fireTween = _body.CreateTween().SetLoops();
            _body._fireTween.TweenCallback(Callable.From(() => { if (Live) show(frame++); }));
            _body._fireTween.TweenInterval(0.13);
        }

        /// <summary>The box everything moves in.</summary>
        public void Room(Vector2 a, Vector2 b)
        {
            _body._sprite.SetFindFx(Colors.White, 0);
            _body._sprite.ShowFind(_plan.Picture, a);
            _body._sprite.FindRegion(a, b);
            _body._sprite.MoveFind(a, 0.01f, 0f);
        }

        public void Finish() => Do(() =>
        {
            _body.PutOut();
            _body._sprite.HideFind();
            _body.BakeStage = "";
            _body.Turn(_right, true, () => _body.Serve(_plan));
        });
    }

    void BeginOven(CookPlan plan, OvenKit kit, SwingRig swinger, bool right, float speed)
    {
        BakeStage = "";
        var go = new CookSteps(this, plan, right, speed);
        var foot = go.At(new Vector2(OvenX, OvenGround));
        var (frame, inside, steaming) = (0, false, false);
        void Peel(Texture2D picture, SwingRig.Pose pose, float grip = PeelEnd)
        {
            swinger.AddTool("peel", picture, new Vector2(grip, 11.5f), fist: kit.Fist);
            swinger.Hold("peel");
            _sprite.ShowSwing(pose);
        }
        Vector2 Blade()                                                      // what lies on the peel, wherever she holds it
        {
            var pose = swinger.Current;
            return go.At(swinger.Hand + (PeelFood - new Vector2(PeelEnd, 11.5f)).Rotated(pose.Angle));
        }
        void Oven()
        {
            _sprite.ShowPot(kit.Behind[frame % kit.Behind.Count], inside ? kit.Front[frame % kit.Front.Count] : null, foot, frame, right);
            _sprite.ShowFire(steaming ? kit.Steam[frame / 2 % kit.Steam.Count] : null, Blade() - new Vector2(0, 4f * K));
        }
        void Slide(Texture2D picture, bool into, double seconds)             // the oven's near side covers the blade once it is in
        {
            go.Do(() => Peel(picture, into ? PeelOut : PeelIn));
            var (a, b) = into ? (PeelOut, PeelIn) : (PeelIn, PeelOut);
            go.During(seconds, f =>
            {
                _sprite.ShowSwing(SwingRig.Blend(a, b, f, into ? "out" : "in"));
                var now = into ? f > 0.4f : f < 0.6f;
                if (now == inside) return;
                inside = now;
                Oven();
            });
        }
        void Carry(bool upright) => go.During(0.5, f =>                      // her hand slides along the handle as she stands it up
        {
            var (a, b) = upright ? (PeelOut, PeelRest) : (PeelRest, PeelOut);
            Peel(kit.Peel, SwingRig.Blend(a, b, f, "out"), Mathf.Lerp(PeelEnd, PeelWait, upright ? f : 1f - f));
        });

        Peel(kit.Peel, PeelOut);
        go.Room(foot + new Vector2(-29f * K, -8), go.At(new Vector2(90, OvenGround - 62)));
        _sprite.SetSoup(null);
        go.Burn(n => { frame = n; Oven(); });

        plan.Started?.Invoke();
        go.Begin();
        go.Wait(1.4);
        go.Do(() => plan.Poured?.Invoke());
        go.Feed(Blade, last => { if (last) Peel(kit.PeelRaw, PeelOut); });
        go.Wait(0.6);
        go.Do(() => BakeStage = "in");
        Slide(kit.PeelRaw, true, 0.8);
        go.Do(() => { _sprite.SetSoup(kit.Raw); Peel(kit.Peel, PeelIn); });
        go.Wait(0.3);
        Slide(kit.Peel, false, 0.4);
        Carry(true);

        // it browns; she sniffs
        go.Do(() => BakeStage = "bake");
        const int Sniffs = 2, Parts = Sniffs * 3;
        for (var part = 0; part < Parts; part++)
        {
            var now = part;
            var pose = (part % 3) switch { 1 => (PeelRest, PeelSniff), 2 => (PeelSniff, PeelRest), _ => (PeelRest, PeelRest) };
            if (part % 3 == 1) go.Do(() => { CookFlips = now / 3 + 1; plan.Moment?.Invoke("sniff"); });
            go.During(part % 3 == 0 ? 1.6 : 0.9, f =>
            {
                _sprite.ShowSwing(SwingRig.Blend(pose.Item1, pose.Item2, Mathf.Min(1f, f * 2f), "out"));
                _sprite.SetSoup(kit.Raw, kit.Done, Mathf.Clamp(((now + f) / Parts - 0.2f) * 1.4f, 0f, 1f));
            });
        }
        go.Do(() => BakeStage = "out");
        Carry(false);
        Slide(kit.Peel, true, 0.5);
        go.Do(() => { _sprite.SetSoup(null); Peel(kit.PeelDone, PeelIn); });
        go.Wait(0.2);
        Slide(kit.PeelDone, false, 0.8);
        go.Do(() => { steaming = true; Oven(); plan.Moment?.Invoke("hot"); });
        go.Wait(1.8);
        go.Finish();
    }

    void BeginIron(CookPlan plan, IronKit kit, SwingRig swinger, bool right, float speed)
    {
        BakeStage = "";
        var go = new CookSteps(this, plan, right, speed);
        var shut = new SwingRig.Pose(CookFrame, new Vector2(45, 84), 0f, 0f, true);
        var lifted = shut with { Grip = new Vector2(45, 80), Angle = 0.12f };
        var open = shut with { FreeAt = IronLid - swinger.FarShoulder(CookFrame) };      // the other hand on the lid's handle
        void Hold(Texture2D picture, SwingRig.Pose pose)
        {
            swinger.AddTool("iron", picture, IronGrip, fist: kit.Fist);
            swinger.Hold("iron");
            _sprite.ShowSwing(pose);
        }
        var plate = go.At(open.Grip + IronPlate - IronGrip);
        var fireAt = go.At(new Vector2(IronFireX, 0)) with { Y = BodySprite.FeetY };
        Hold(kit.Open, open);
        go.Room(fireAt + new Vector2(-CampReach, -8), plate + new Vector2(CampReach, -28f * K));
        go.Burn(n => _sprite.ShowFire(plan.Fire[n % plan.Fire.Count], fireAt, behind: true));

        void Clamp(double shakes)
        {
            go.Do(() => { BakeStage = "shut"; Hold(kit.Shut, shut); _sprite.Chips(plate, 3); });
            go.Move(shut, lifted, 0.1, "out");
            go.Move(lifted, shut, 0.1, "in");
            for (var i = 0; i < shakes; i++)
            {
                go.Wait(GD.RandRange(0.7, 1.1));
                go.Move(shut, lifted, 0.2, "out");
                go.Move(lifted, shut, 0.2, "in");
            }
            go.Wait(0.5);
        }

        plan.Started?.Invoke();
        go.Begin();
        go.Wait(1.4);
        go.Do(() => plan.Poured?.Invoke());
        go.Feed(() => plate, last => { if (last) Hold(kit.Raw, open); });
        go.Wait(0.9);
        go.Do(() => plan.Moment?.Invoke("shut"));
        Clamp(2);
        var peeks = Math.Clamp(plan.Flips, 2, 3);
        for (var n = 1; n <= peeks; n++)
        {
            var (number, golden) = (n, n == peeks);
            go.Do(() =>
            {
                CookFlips = number;
                BakeStage = golden ? "done" : "peek";
                Hold(golden ? kit.Done : kit.Pale, open);
                plan.Moment?.Invoke(golden ? "peek_done" : "peek");
            });
            go.Wait(golden ? 1.8 : 1.3);
            if (!golden) Clamp(1);
        }
        go.Finish();
    }
}
