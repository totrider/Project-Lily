using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Cooking: on the ground she turns to the side, crouches with a frying pan over a little fire, drops the things in, flips the
// pancake a few times (now and then one lands on her head), then turns to the front and holds the stack up. The arms are the
// swing rig's. What she cooks and says is the caller's (Brain.Cooking.cs): this file is the moves. Every interruption ends it
// at once through StopTween.
public partial class BodyController
{
    /// <summary>One go at the pan. <see cref="Served"/> when the food is ready (she holds it up), <see cref="Ended"/> when it
    /// is over (true) or was cut short (false). With <see cref="Eat"/> she eats it there and then.</summary>
    public sealed record CookPlan(Texture2D Pan, IReadOnlyList<Texture2D> Fire, IReadOnlyList<Texture2D> Feed, Texture2D Batter, Texture2D Golden,
        Texture2D Picture, int Flips, bool Head, bool Eat, Action? Started = null, Action? Poured = null, Action? Flipped = null, Action? OnHead = null,
        Action? Served = null, Action<bool>? Ended = null, bool Jug = false, IReadOnlyList<Texture2D>? Breath = null, CampKit? Kit = null, PotKit? Pot = null, Action? Tasted = null,
        OvenKit? Oven = null, IronKit? Iron = null, Action<string>? Moment = null, Texture2D? Empty = null,
        PanMoves? Moves = null);

    bool _cooking;
    CookPlan? _cook;
    Tween? _fireTween;
    double _lastCook = -1e9;

    public bool Cooking => _cooking;
    public double CookChance { get; set; } = 0.08;
    public double CookCooldown { get; set; } = 600;
    public Func<bool>? CookOnWander { get; set; }
    /// <summary>Playback speed of the cooking (1 = as designed; the self-test speeds it up).</summary>
    public float CookSpeed { get; set; } = 1f;
    /// <summary>How often the pancake has been flipped in the go going on (or the last one).</summary>
    public int CookFlips { get; private set; }

    bool CookOnPause() => CookOnWander != null && State == BodyState.Ground && Time.GetTicksMsec() / 1000.0 - _lastCook >= CookCooldown
        && GD.Randf() < CookChance && CookOnWander();

    // frame px, facing left: the crouched body, her fist on the pan's handle at rest and at the top of a flip
    const int CookFrame = 6;
    static readonly Vector2 PanGrip = new(23, 3), BowlFromGrip = new(-15, -3);
    static readonly SwingRig.Pose PanRest = new(CookFrame, new Vector2(47, 89), 0.04f, 0f, true);
    static readonly SwingRig.Pose PanUp = new(CookFrame, new Vector2(44, 81), 0.42f, 0f, true);
    // the jug (cook_jug): her fist on its handle; its mouth and spout from there
    static readonly Vector2 JugGrip = new(14, 8), JugMouth = new(-8, -6), JugSpout = new(-13, -4);

    /// <summary>She cooks where she stands (on the ground only). False if she cannot right now or has no art for it.</summary>
    public bool Cook(CookPlan plan)
    {
        if (!IdleOnGround || _digging || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null
            || _sprite.Swinger is not { Loaded: true } swinger || !_sprite.HasAnimation("swingbody_side")) return false;
        StopTween();
        _wander.Stop();
        _cooking = true;
        _cook = plan;
        _lastCook = Time.GetTicksMsec() / 1000.0;
        CookFlips = 0;
        var speed = Math.Max(0.1f, CookSpeed);
        var right = GD.Randf() < 0.5f;
        bool Live() => _cooking && _cook == plan;
        Vector2 At(Vector2 frame)
        {
            var w = BodySprite.FrameToWindow(frame);
            return right ? new Vector2(BodySprite.WindowSize.X - w.X, w.Y) : w;
        }
        Vector2 Bowl(SwingRig.Pose p) => At(swinger.Hand + BowlFromGrip.Rotated(p.Angle));

        void Begin()
        {
            if (!Live()) return;
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(SwingBody(right));
            if (plan.Jug) { BeginShake(); return; }
            if (plan.Pot != null) { BeginPot(plan, plan.Pot, swinger, right, speed); return; }
            if (plan.Oven != null) { BeginOven(plan, plan.Oven, swinger, right, speed); return; }
            if (plan.Iron != null) { BeginIron(plan, plan.Iron, swinger, right, speed); return; }
            if (plan.Kit != null) { BeginCamp(plan, plan.Kit, swinger, right, speed); return; }
            swinger.AddTool("pan", plan.Pan, PanGrip);
            swinger.Hold("pan");
            _sprite.ShowSwing(PanRest);
            var rest = Bowl(PanRest);
            var head = At(new Vector2(57, _sprite.FeetRow - 90));
            var apex = new Vector2(rest.X, Math.Max(16f, head.Y - 34f * K));
            var fireAt = new Vector2(rest.X, BodySprite.FeetY);
            var pocket = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - 70f * K);
            // the box everything here moves in: the fire on the ground, the flight of the pancake, her head
            _sprite.SetFindFx(Colors.White, 0);
            _sprite.ShowFind(plan.Batter, rest);
            _sprite.FindRegion(fireAt + new Vector2(-CampReach, -8), apex + new Vector2(CampReach, 0));
            _sprite.MoveFind(rest, 0.01f, 0f);

            var frame = 0;
            _fireTween = CreateTween().SetLoops();
            _fireTween.TweenCallback(Callable.From(() => { if (Live()) _sprite.ShowFire(plan.Fire[frame++ % plan.Fire.Count], fireAt, behind: true); }));
            _fireTween.TweenInterval(0.13);

            plan.Started?.Invoke();
            _tween = CreateTween();
            _tween.TweenInterval(1.4 / speed);
            _tween.TweenCallback(Callable.From(() => { if (Live()) plan.Poured?.Invoke(); }));
            foreach (var thing in plan.Feed)
            {
                var picture = thing;
                _tween.TweenMethod(Callable.From<float>(f =>
                {
                    if (Live()) _sprite.MoveFeed(picture, pocket.Lerp(rest, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 30f * K), 0.8f);
                }), 0f, 1f, 0.42 / speed);
                _tween.TweenCallback(Callable.From(() => { if (Live()) { _sprite.MoveFeed(null, rest); _sprite.Chips(rest, 2); } }));
                _tween.TweenInterval(0.12 / speed);
            }
            // the batter spreads and sizzles
            _tween.TweenMethod(Callable.From<float>(f => { if (Live()) _sprite.MoveFind(rest, Mathf.Lerp(0.3f, 1f, f)); }), 0f, 1f, 0.5 / speed);
            _tween.TweenInterval(1.4 / speed);
            // a stew is not flipped: it bubbles, then changes colour
            if (plan.Flips == 0)
            {
                for (var bubble = 0; bubble < 4; bubble++)
                {
                    _tween.TweenCallback(Callable.From(() => { if (Live()) _sprite.Chips(rest, 2); }));
                    _tween.TweenInterval(0.7 / speed);
                }
                _tween.TweenCallback(Callable.From(() => { if (Live()) _sprite.TurnFind(plan.Golden, rest); }));
                _tween.TweenInterval(1.0 / speed);
            }
            for (var n = 1; n <= plan.Flips; n++)
            {
                var number = n;
                if (plan.Moves != null) { PanMove(plan, plan.Moves, number, rest, apex, speed, Pose); continue; }
                var onHead = plan.Head && number == plan.Flips - 1 || plan.Head && plan.Flips == 1;
                var from = number == 1 ? plan.Batter : plan.Golden;
                _tween.TweenMethod(Callable.From<float>(f => Pose(SwingRig.Blend(PanRest, PanUp, f, "in"))), 0f, 1f, 0.14 / speed);
                _tween.TweenCallback(Callable.From(() => { if (Live()) { CookFlips = number; plan.Flipped?.Invoke(); } }));
                var to = onHead ? head : rest;
                _tween.TweenMethod(Callable.From<float>(f =>
                {
                    if (!Live()) return;
                    // up and over, turning (seen edge-on: it gets thin and fat again), and down into the pan or onto her
                    var at = rest.Lerp(to, f);
                    at.Y -= Mathf.Sin(f * Mathf.Pi) * (rest.Y - apex.Y);
                    var turned = Mathf.Cos(f * Mathf.Tau);
                    _sprite.TurnFind(f < 0.5f ? from : plan.Golden, at, Mathf.Max(0.2f, Mathf.Abs(turned)));
                    if (f > 0.25f) Pose(SwingRig.Blend(PanUp, PanRest, Mathf.Clamp((f - 0.25f) * 3f, 0f, 1f), "out"));
                }), 0f, 1f, 0.75 / speed);
                if (onHead)
                {
                    _tween.TweenCallback(Callable.From(() => { if (Live()) { LandSquash(0.5f); plan.OnHead?.Invoke(); } }));
                    _tween.TweenInterval(2.2 / speed);
                    _tween.TweenMethod(Callable.From<float>(f =>
                    {
                        if (Live()) _sprite.TurnFind(plan.Golden, head.Lerp(rest, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 22f * K));
                    }), 0f, 1f, 0.4 / speed);
                }
                _tween.TweenCallback(Callable.From(() => { if (Live()) _sprite.Chips(rest, 3); }));
                _tween.TweenInterval(GD.RandRange(0.5, 1.1) / speed);
            }
            _tween.TweenCallback(Callable.From(() => { if (Live()) { PutOut(); _sprite.HideFind(); Turn(right, true, () => Serve(plan)); } }));
        }

        void Pose(SwingRig.Pose p) { if (Live()) _sprite.ShowSwing(p); }

        // a drink: standing, the things go into the jug, she shakes it and pours a glass
        void BeginShake()
        {
            var hand = swinger.Shoulder(0) + new Vector2(-13, 1);
            var rest = new SwingRig.Pose(0, hand, 0f, 0f, true);
            var high = new SwingRig.Pose(0, hand + new Vector2(1, -5), 0.3f, 0f, true);
            var low = new SwingRig.Pose(0, hand + new Vector2(-1, 4), -0.3f, 0f, true);
            var pour = new SwingRig.Pose(0, hand + new Vector2(2, -2), -0.9f, 0f, true);
            swinger.AddTool("jug", plan.Pan, JugGrip);
            swinger.Hold("jug");
            _sprite.ShowSwing(rest);
            var mouth = At(hand + JugMouth);
            var glass = At(pour.Grip + JugSpout.Rotated(pour.Angle)) + new Vector2(0, 11f * K);
            var pocket = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - 70f * K);
            _sprite.SetFindFx(Colors.White, 0);
            _sprite.ShowFind(plan.Golden, glass);
            _sprite.FindRegion(glass, mouth + new Vector2(0, -30f * K));
            _sprite.MoveFind(glass, 0.01f, 0f);
            void Fill(Texture2D picture, SwingRig.Pose p)
            {
                if (!Live()) return;
                swinger.AddTool("jug", picture, JugGrip);
                swinger.Hold("jug");
                _sprite.ShowSwing(p);
            }

            plan.Started?.Invoke();
            _tween = CreateTween();
            _tween.TweenInterval(1.2 / speed);
            _tween.TweenCallback(Callable.From(() => { if (Live()) plan.Poured?.Invoke(); }));
            foreach (var thing in plan.Feed)
            {
                var picture = thing;
                _tween.TweenMethod(Callable.From<float>(f =>
                {
                    if (Live()) _sprite.MoveFeed(picture, pocket.Lerp(mouth, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 30f * K), 0.7f);
                }), 0f, 1f, 0.42 / speed);
                _tween.TweenCallback(Callable.From(() => { if (Live()) _sprite.MoveFeed(null, mouth); }));
                _tween.TweenInterval(0.12 / speed);
            }
            _tween.TweenCallback(Callable.From(() => Fill(plan.Batter, rest)));
            _tween.TweenInterval(0.4 / speed);
            for (var n = 1; n <= Math.Max(1, plan.Flips); n++)
            {
                var number = n;
                _tween.TweenCallback(Callable.From(() => { if (Live()) { CookFlips = number; plan.Flipped?.Invoke(); } }));
                for (var k = 0; k < 2; k++)
                {
                    _tween.TweenMethod(Callable.From<float>(f => Pose(SwingRig.Blend(low, high, f, "in"))), 0f, 1f, 0.13 / speed);
                    _tween.TweenMethod(Callable.From<float>(f => Pose(SwingRig.Blend(high, low, f, "out"))), 0f, 1f, 0.13 / speed);
                }
                _tween.TweenInterval(0.25 / speed);
            }
            _tween.TweenMethod(Callable.From<float>(f => Pose(SwingRig.Blend(low, pour, f, "out"))), 0f, 1f, 0.35 / speed);
            _tween.TweenMethod(Callable.From<float>(f => { if (Live()) _sprite.MoveFind(glass, Mathf.Lerp(0.6f, 1f, f), f); }), 0f, 1f, 0.6 / speed);
            _tween.TweenInterval(0.5 / speed);
            _tween.TweenCallback(Callable.From(() => Fill(plan.Pan, rest)));
            _tween.TweenInterval(0.6 / speed);
            _tween.TweenCallback(Callable.From(() => { if (Live()) { _sprite.HideFind(); Turn(right, true, () => Serve(plan)); } }));
        }

        Turn(right, false, Begin);
        return true;
    }

    void PutOut()
    {
        _fireTween?.Kill();
        _fireTween = null;
        _sprite.ShowFire(null);
        _sprite.HidePot();
        SheatheShow();
    }

    /// <summary>Facing the front again she holds the stack over her head, then eats it or puts it away.</summary>
    void Serve(CookPlan plan)
    {
        if (!_cooking || _cook != plan) return;
        var speed = Math.Max(0.1f, CookSpeed);
        var hands = Vector2.Zero;
        var arms = _sprite.HasAnimation("present_start") && _sprite.TryGetHold("present", out hands);
        _sprite.Play(arms ? "present_start" : "idle");
        var half = plan.Picture.GetSize() * BodySprite.ArtScale / 2f;
        var centre = BodySprite.WindowSize.X / 2f;
        var show = arms ? new Vector2(hands.X, hands.Y - half.Y - 4) : new Vector2(centre, BodySprite.FeetY - BodySprite.Headroom);
        var pocket = new Vector2(centre - 22f * K, BodySprite.FeetY - 76f * K);
        var mouth = new Vector2(centre, BodySprite.FeetY - EyeHeight + 20f * K);
        FindLift = Math.Max(0, Mathf.CeilToInt(BodySprite.FeetY - BodySprite.Headroom - (show.Y - half.Y)) + 8);
        _sprite.SetFindFx(Colors.White, 0);
        _sprite.ShowFind(plan.Picture, show);
        _sprite.FindRegion(show, pocket);
        plan.Served?.Invoke();
        LandSquash(0.6f);
        if (plan.Breath is { Count: > 0 } flames)
        {
            var breath = 0;
            _fireTween = CreateTween().SetLoops(12);
            _fireTween.TweenCallback(Callable.From(() => _sprite.ShowFire(flames[breath++ % flames.Count], mouth + new Vector2(0, 14f * K), 0.6f)));
            _fireTween.TweenInterval(0.12 / speed);
            _fireTween.Finished += () => { if (_cooking && _cook == plan) _sprite.ShowFire(null); };
        }
        _tween = CreateTween();
        _tween.TweenInterval(2.6 / speed);
        _tween.TweenCallback(Callable.From(() => { if (_cooking && _cook == plan && arms) _sprite.Play("idle"); }));
        if (plan.Eat)
        {
            _tween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(show.Lerp(mouth, f))), 0f, 1f, 0.35 / speed);
            for (var bite = 1; bite <= 3; bite++)
            {
                var (number, size) = (bite, plan.Jug || plan.Empty != null ? 1f : 1f - 0.25f * bite);      // (a bowl is emptied, not eaten)
                _tween.TweenCallback(Callable.From(() => { _sprite.MoveFind(mouth, size); if (number == 3 && plan.Empty != null) _sprite.TurnFind(plan.Empty, mouth); if (!plan.Jug) _sprite.Chips(mouth, 3); LandSquash(0.2f); }));
                _tween.TweenInterval(0.55 / speed);
            }
        }
        else _tween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(show.Lerp(pocket, f), 1f - 0.7f * f)), 0f, 1f, 0.35 / speed);
        _tween.TweenCallback(Callable.From(() => FinishCook(plan)));
    }

    /// <summary>Debug: she cooks now.</summary>
    public string DebugCook(CookPlan plan)
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Ground) { Fall(); return "she is on a window: she climbs down first, press again"; }
        return Cook(plan) ? (plan.Jug ? "drink time" : "cooking time") : "she cannot cook right now (or the art is missing)";
    }

    void FinishCook(CookPlan plan)
    {
        if (!_cooking || _cook != plan) return;
        _cooking = false;
        _cook = null;
        FindLift = 0;
        PutOut();
        _sprite.HideFind();
        UpdateAnimation();
        ScheduleWander();
        plan.Ended?.Invoke(true);
    }

    void EndCook()
    {
        if (!_cooking) return;
        _cooking = false;
        var plan = _cook;
        _cook = null;
        FindLift = 0;
        PutOut();
        _sprite.HideFind();
        plan?.Ended?.Invoke(false);
    }
}
