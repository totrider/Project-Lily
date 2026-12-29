using System;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

// Fishing: on the ground she turns to the side, sits down on a bucket with her rod and casts into a little pond. After a
// while the float goes under; a click then helps her. She yanks, holds the catch up on the line and drops it into her pouch
// (or lets it go back), and casts again or packs up. The arms are the swing rig's; the pond, rod and line are a window of
// their own (FishingWindow.cs). What bites and what she says is the caller's (Brain.Fishing.cs): this file is the moves.
// Every interruption ends it at once through StopTween.
public partial class BodyController
{
    /// <summary>What came up: its picture (null = it got away), whether she lets it go again, how long she holds it up.</summary>
    public sealed record FishCatch(Texture2D? Picture, bool Released, double HoldSeconds, bool Upright = false, Texture2D? Gift = null, Action? Given = null);

    /// <summary>
    /// One go at the pond. <see cref="Wait"/> is asked before every bite (seconds); the float stays under for
    /// <see cref="Window"/> seconds; <see cref="Strike"/> is given whether the user helped and says what came up.
    /// <see cref="Ended"/> when she has packed up (true) or was cut short (false).
    /// </summary>
    public sealed record FishPlan(string Water, int Casts, Func<double> Wait, double Window, Func<bool, FishCatch> Strike,
        Action? Started = null, Action? Cast = null, Action? Bite = null, Action<bool>? Ended = null, FishSplash.Style? Splash = null);

    bool _fishing;
    FishPlan? _fish;
    Tween? _bobTween;
    Action<bool>? _strike;                  // set while the float is under
    double _lastFish = -1e9;

    public bool Fishing => _fishing;
    /// <summary>True while the float is under and a click helps.</summary>
    public bool FishBiting => _strike != null;
    /// <summary>Casts made in the go going on (or the last one).</summary>
    public int FishCasts { get; private set; }
    /// <summary>The window the pond is shown in (null = she cannot fish).</summary>
    public FishingWindow? Water { get; private set; }
    public double FishChance { get; set; } = 0.04;
    public double FishCooldown { get; set; } = 900;
    public Func<bool>? FishOnWander { get; set; }
    /// <summary>Playback speed of the fishing (1 = as designed; the self-test speeds it up).</summary>
    public float FishSpeed { get; set; } = 1f;

    public void UseWater(FishingWindow water)
    {
        Water = water;
        water.Clicked += () => _strike?.Invoke(true);
        water.Revealed += () => _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, water.GetWindowId()));
    }

    bool FishOnPause() => FishOnWander != null && State == BodyState.Ground && Time.GetTicksMsec() / 1000.0 - _lastFish >= FishCooldown
        && GD.Randf() < FishChance && FishOnWander();

    const int SeatStill = 7;                                                     // lily_swing's sitting body
    const float RodLow = 0.12f, RodUp = 1.05f;
    // frame px from her near shoulder, facing left
    static readonly Vector2 HandLow = new(-16, 9), HandUp = new(-8, 2);
    const float BucketX = 7, PondX = -104, PondHalf = 56, FloatX = -93;      // (the ponds are 112 wide: lily_ponds.py)

    /// <summary>She fishes where she stands (on the ground only). False if she cannot right now or has no art for it.</summary>
    public bool Fish(FishPlan plan)
    {
        var rod = BodySprite.Part("fish_rod_00.png");
        var bob = BodySprite.Part("fish_float_00.png");
        var under = BodySprite.Part("fish_float_01.png");
        var bucket = BodySprite.Part("fish_bucket_00.png");
        var ponds = new[] { 0, 1, 2 }.Select(i => BodySprite.Part($"fish_pond_{plan.Water}_{i:00}.png")).ToArray();
        if (!IdleOnGround || _digging || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null || Water == null
            || _sprite.Swinger is not { Loaded: true } swinger || !_sprite.HasAnimation("swingbody_side") || _sprite.FrameCount("swingbody_side") <= SeatStill
            || rod == null || bob == null || under == null || bucket == null || ponds[0] == null || ponds[1] == null || ponds[2] == null) return false;

        var shoulder = swinger.Shoulder(SeatStill);
        // which way there is room for the pond beside her
        var reach = BodySprite.FrameToWindow(new Vector2(shoulder.X + PondX - PondHalf, 0)).X;          // left of her window's left edge: negative
        var room = UsableRect();
        var leftOk = _win.Position.X + reach >= room.Position.X;
        var rightOk = _win.Position.X + BodySprite.WindowSize.X - reach <= room.End.X;
        if (!leftOk && !rightOk) return false;
        var right = leftOk && rightOk ? GD.Randf() < 0.5f : rightOk;

        StopTween();
        _wander.Stop();
        _fishing = true;
        _fish = plan;
        _lastFish = Time.GetTicksMsec() / 1000.0;
        FishCasts = 0;
        var speed = Math.Max(0.1f, FishSpeed);
        var water = Water;
        var scene = water.Show;
        bool Live() => _fishing && _fish == plan;

        var feet = _sprite.FeetRow;
        var pondFoot = BodySprite.FrameToWindow(new Vector2(shoulder.X + PondX, feet + 1));
        var floatRest = BodySprite.FrameToWindow(new Vector2(shoulder.X + FloatX, feet - 12));
        var seatFoot = BodySprite.FrameToWindow(new Vector2(shoulder.X + BucketX, feet));
        var pocket = BodySprite.FrameToWindow(new Vector2(shoulder.X, shoulder.Y + 26));
        var low = new SwingRig.Pose(SeatStill, shoulder + HandLow, RodLow, -5f);
        var high = new SwingRig.Pose(SeatStill, shoulder + HandUp, RodUp, -5f);
        var bitten = false;

        // the rod and arms at 0 (waiting) .. 1 (yanked up)
        void Raise(float f)
        {
            if (!Live()) return;
            _sprite.ShowSwing(SwingRig.Blend(low, high, f));
            scene.Hand = BodySprite.FrameToWindow(swinger.Hand);
            scene.Tilt = Mathf.Lerp(RodLow, RodUp, f);
        }

        void Begin()
        {
            if (!Live()) return;
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(SwingBody(right));
            swinger.HoldNothing();
            Raise(1f);
            _sprite.ShowSeat(bucket, seatFoot);
            _sprite.FindRegion(seatFoot + new Vector2(0, -bucket.GetHeight() * BodySprite.ArtScale / 2f), pocket);

            (scene.Pond, scene.PondFoot, scene.Rod, scene.Fist) = (ponds[0], pondFoot, rod, BodySprite.Part("wieldpart_fist_00.png"));
            (scene.Float, scene.LineEnd, scene.Fish) = (null, null, null);
            var her = _win.Position;
            var wide = BodySprite.WindowSize.X;
            var far = Mathf.CeilToInt(-reach) + 8;
            var box = new Rect2I(right ? her.X : her.X - far, her.Y, wide + far, BodySprite.WindowSize.Y + 8);
            water.Begin(box, her, wide, right);

            var frame = 0;
            _bobTween = CreateTween().SetLoops();
            _bobTween.TweenInterval(0.45);
            _bobTween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                scene.Pond = ponds[++frame % ponds.Length];
                if (scene.Float != null && !bitten)
                {
                    scene.FloatAt = floatRest + new Vector2(0, frame % 2 * BodySprite.ArtScale);
                    scene.LineEnd = scene.FloatAt + new Vector2(0, -4 * BodySprite.ArtScale);
                }
                water.Redraw();
            }));

            plan.Started?.Invoke();
            _tween = CreateTween();
            _tween.TweenInterval(1.0 / speed);
            _tween.TweenCallback(Callable.From(CastOut));
        }

        void CastOut()
        {
            if (!Live()) return;
            FishCasts++;
            bitten = false;
            scene.Fish = null;
            plan.Cast?.Invoke();
            var from = water.Tip;
            _tween = CreateTween();
            _tween.TweenMethod(Callable.From<float>(f => { Raise(1f - f); water.Redraw(); }), 0f, 1f, 0.3 / speed);
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                scene.Float = bob;
                scene.FloatAt = from.Lerp(floatRest, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 20f * BodySprite.ArtScale);
                scene.LineEnd = scene.FloatAt + new Vector2(0, -4 * BodySprite.ArtScale);
                water.Redraw();
            }), 0f, 1f, 0.4 / speed);
            _tween.TweenInterval(Math.Max(0.2, plan.Wait()) / speed);
            _tween.TweenCallback(Callable.From(Bite));
        }

        void Bite()
        {
            if (!Live()) return;
            bitten = true;
            scene.Float = under;
            scene.FloatAt = floatRest + new Vector2(0, 2 * BodySprite.ArtScale);
            scene.LineEnd = scene.FloatAt;
            water.Redraw();
            water.BeginSplash(floatRest, plan.Splash ?? FishSplash.Style.Water, speed);
            _strike = helped => Strike(helped);
            plan.Bite?.Invoke();
            _tween = CreateTween();
            _tween.TweenInterval(Math.Max(0.1, plan.Window) / speed);
            _tween.TweenCallback(Callable.From(() => Strike(false)));
        }

        void Strike(bool helped)
        {
            if (!Live() || _strike == null) return;
            _strike = null;
            _tween?.Kill();
            water.EndSplash();
            var got = plan.Strike(helped);
            if (!Live()) return;
            scene.Float = null;
            scene.LineEnd = null;
            _tween = CreateTween();
            _tween.TweenMethod(Callable.From<float>(f => { Raise(f); water.Redraw(); }), 0f, 1f, 0.15 / speed);
            if (got.Picture is { } fish)
            {
                // it hangs from the line by its mouth: the picture faces left, so a quarter turn puts the head up (one that
                // is drawn upright, a crab or a boot, hangs as it is)
                var turn = got.Upright ? 0f : Mathf.Pi / 2f;
                var half = (got.Upright ? fish.GetHeight() : fish.GetWidth()) / 2f * BodySprite.ArtScale;
                var drop = 14f * BodySprite.ArtScale;
                Vector2 hang = default;
                _tween.TweenCallback(Callable.From(() =>
                {
                    if (!Live()) return;
                    hang = water.Tip + new Vector2(0, drop + half);
                    (scene.Fish, scene.FishAt, scene.FishTurn, scene.FishScale) = (fish, hang, turn, 1f);
                    scene.LineEnd = hang - new Vector2(0, half - BodySprite.ArtScale);
                    water.Redraw();
                }));
                _tween.TweenInterval(got.HoldSeconds / speed);
                var to = got.Released ? floatRest : pocket;
                _tween.TweenMethod(Callable.From<float>(f =>
                {
                    if (!Live()) return;
                    scene.LineEnd = null;
                    scene.FishAt = hang.Lerp(to, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 26f * BodySprite.ArtScale);
                    scene.FishTurn = Mathf.Lerp(turn, got.Released ? -turn : turn, f);
                    scene.FishScale = got.Released ? 1f : 1f - 0.7f * f;
                    water.Redraw();
                }), 0f, 1f, (got.Released ? 0.7 : 0.35) / speed);
                _tween.TweenCallback(Callable.From(() => { scene.Fish = null; water.Redraw(); }));
                _tween.TweenInterval(0.6 / speed);
                // the thanks: it rises out of the pond, she has a look, and it goes into her pouch
                if (got.Gift is { } gift)
                {
                    var shown = floatRest + new Vector2(14, -34) * BodySprite.ArtScale;
                    _tween.TweenCallback(Callable.From(() =>
                    {
                        if (!Live()) return;
                        (scene.Fish, scene.FishAt, scene.FishTurn, scene.FishScale) = (gift, floatRest, 0f, 1f);
                        got.Given?.Invoke();
                        water.Redraw();
                    }));
                    _tween.TweenMethod(Callable.From<float>(f => { if (Live()) { scene.FishAt = floatRest.Lerp(shown, f); water.Redraw(); } }), 0f, 1f, 0.6 / speed);
                    _tween.TweenInterval(1.8 / speed);
                    _tween.TweenMethod(Callable.From<float>(f =>
                    {
                        if (!Live()) return;
                        scene.FishAt = shown.Lerp(pocket, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 20f * BodySprite.ArtScale);
                        scene.FishScale = 1f - 0.7f * f;
                        water.Redraw();
                    }), 0f, 1f, 0.45 / speed);
                    _tween.TweenCallback(Callable.From(() => { scene.Fish = null; water.Redraw(); }));
                    _tween.TweenInterval(0.4 / speed);
                }
            }
            else _tween.TweenInterval(1.6 / speed);
            _tween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                if (FishCasts < plan.Casts) CastOut();
                else
                {
                    PackUp();
                    Turn(right, true, () => FinishFish(plan));
                }
            }));
        }

        Turn(right, false, Begin);
        return true;
    }

    /// <summary>The user helps with a bite (the debug window and the test; a click on the pond does the same).</summary>
    public bool HelpFish()
    {
        if (_strike == null) return false;
        _strike(true);
        return true;
    }

    void PackUp()
    {
        _bobTween?.Kill();
        _bobTween = null;
        _strike = null;
        Water?.PutAway();
        _sprite.ShowSeat(null);
        _sprite.HideFind();
    }

    /// <summary>Debug: she fishes now.</summary>
    public string DebugFish(FishPlan plan)
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Ground) { Fall(); return "she is on a window: she climbs down first, press again"; }
        return Fish(plan) ? "gone fishing (click the pond when the float goes under)" : "she cannot fish right now (no room for the pond, or the art is missing)";
    }

    void FinishFish(FishPlan plan)
    {
        if (!_fishing || _fish != plan) return;
        _fishing = false;
        _fish = null;
        UpdateAnimation();
        ScheduleWander();
        plan.Ended?.Invoke(true);
    }

    void EndFish()
    {
        if (!_fishing) return;
        _fishing = false;
        var plan = _fish;
        _fish = null;
        PackUp();
        plan?.Ended?.Invoke(false);
    }
}
