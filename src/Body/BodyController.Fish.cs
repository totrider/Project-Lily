using System;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

// Fishing: on the ground she turns to the side, sits down on a bucket with her rod and casts into a little pond. After a
// while the float goes under; a click then helps her. She pulls and it pulls back, then it is flung out of the water, swings
// on the line until it hangs still, and goes into her pouch (or back into the pond), and she casts again or packs up. What
// hangs on the line and how the rod bends is physics (FishLine.cs). The arms are the swing rig's; the pond, rod and line are a window of
// their own (FishingWindow.cs). What bites and what she says is the caller's (Brain.Fishing.cs): this file is the moves.
// Every interruption ends it at once through StopTween.
public partial class BodyController
{
    /// <summary>
    /// What came up: its picture (null = it got away), whether she lets it go again, how long she holds it up. <paramref name="Fight"/> =
    /// how long it pulls back, seconds (0 = a dead weight: it neither fights nor wriggles). <paramref name="Landed"/> when it is out of the
    /// water, or has got away: not before that can she say what it is. A <paramref name="Chest"/> is set down beside her and ends the go: she opens it.
    /// </summary>
    public sealed record FishCatch(Texture2D? Picture, bool Released, double HoldSeconds, bool Upright = false, Texture2D? Gift = null, Action? Given = null,
        double Fight = 0, Action? Landed = null, DigPlan? Chest = null);

    /// <summary>
    /// One go at the pond. <see cref="Wait"/> is asked before every bite (seconds); the float stays under for
    /// <see cref="Window"/> seconds; <see cref="Strike"/> is given whether the user helped and says what came up.
    /// <see cref="Ended"/> when she has packed up (true) or was cut short (false).
    /// </summary>
    public sealed record FishPlan(string Water, int Casts, Func<double> Wait, double Window, Func<bool, FishCatch> Strike,
        Action? Started = null, Action? Cast = null, Action? Bite = null, Action<bool>? Ended = null, FishSplash.Style? Splash = null);

    bool _fishing;
    FishPlan? _fish;
    Vector2 _seatLeft;                         // the foot of her bucket as if she faced left, window px
    Tween? _bobTween, _rodTween;               // the water; the rod, line and bobber that move by themselves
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

    /// <summary>What she is doing at the pond: "" (not fishing), "ready", "cast", "wait", "bite", "fight", "fling", "keep", "release", "gift", "chest", "pack".</summary>
    public string FishStage { get; private set; } = "";
    /// <summary>The line, the rod's bend and what hangs on it, as it moves now.</summary>
    public FishLine FishLine { get; } = new();

    const float RodLow = 0.12f, RodUp = 1.05f;
    // frame px from her near shoulder, facing left
    static readonly Vector2 HandLow = new(-16, 9), HandUp = new(-8, 2);
    const float PondX = -104, PondHalf = 56, FloatX = -92.5f;                // (the ponds are 112 wide: lily_ponds.py)
    const int PondLoop = 12, PondLight = 3;                                  // its pictures, and how many of them performance mode shows
    const double PondRound = 1.7;                                            // seconds for once round
    const float FloatUp = 8.5f;                                              // the water's surface there, above her feet
    const float Shown = 0.62f;                                               // how far up she holds the rod with a catch on it (it hangs clear of her)
    const float HangRope = 22f, HangShort = 15f, HangLow = 68f;              // the line with a catch: shorter for a long one, which would trail in the pond
    const float BobRope = 9f, BobAbove = 13f;                                // the line without a catch; the bobber's knot above the catch

    /// <summary>She fishes where she stands (on the ground only). False if she cannot right now or has no art for it.</summary>
    public bool Fish(FishPlan plan)
    {
        var bucket = BodySprite.Part("fish_bucket_00.png");
        // the pond is a loop of pictures; performance mode shows a few of them, slower
        var skip = Effects.Light ? PondLoop / PondLight : 1;
        var ponds = Enumerable.Range(0, PondLoop / skip).Select(i => BodySprite.Part($"fish_pond_{plan.Water}_{i * skip:00}.png")).TakeWhile(p => p != null).ToArray();
        if (!IdleOnGround || _digging || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null || Water == null
            || _sprite.Swinger is not { Loaded: true } swinger || !_sprite.HasAnimation("swingbody_side") || _sprite.FrameCount("swingbody_side") <= SwingRig.SeatStill
            || bucket == null || ponds.Length == 0) return false;

        var shoulder = swinger.Shoulder(SwingRig.SeatStill);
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
        TakeRod();
        var tackle = _tackle!;
        _lastFish = Time.GetTicksMsec() / 1000.0;
        FishCasts = 0;
        var speed = Math.Max(0.1f, FishSpeed);
        var water = Water;
        var scene = water.Show;
        bool Live() => _fishing && _fish == plan;

        var feet = _sprite.FeetRow;
        var pondFoot = BodySprite.FrameToWindow(new Vector2(shoulder.X + PondX, feet + 1));
        var surface = BodySprite.FrameToWindow(new Vector2(shoulder.X + FloatX, feet - FloatUp));
        var seatFoot = BodySprite.FrameToWindow(new Vector2(shoulder.X + SwingRig.BucketX, feet));
        var pocket = BodySprite.FrameToWindow(new Vector2(shoulder.X, shoulder.Y + 26));
        var low = new SwingRig.Pose(SwingRig.SeatStill, shoulder + HandLow, RodLow, -5f);
        var high = new SwingRig.Pose(SwingRig.SeatStill, shoulder + HandUp, RodUp, -5f);
        var art = BodySprite.ArtScale;
        var at = surface / art;                                              // the line is worked out in art pixels
        var line = FishLine;
        var style = plan.Splash ?? FishSplash.Style.Water;
        var afloat = false;                                                  // the bobber lies on the water and waits
        var clock = 0f;                                                      // of the parts that move
        var lift = 1f;

        // the rod and arms at 0 (waiting) .. 1 (up); a little beyond at both ends as she swings it. Shake: her hands, art px
        void Hold(float f, Vector2 shake = default)
        {
            if (!Live()) return;
            lift = f;
            var pose = SwingRig.Blend(low, high, f);
            _sprite.ShowSwing(pose with { Grip = pose.Grip + shake });
            scene.Hand = BodySprite.FrameToWindow(swinger.Hand);
            scene.Tilt = Mathf.Lerp(RodLow, RodUp, f);
        }
        Vector2 Tip(float bend) => tackle.TipFrom(scene.Hand / art, scene.Tilt, bend);

        void Bob(GearArt.BobLook look, Vector2 where) =>
            (scene.Bob, scene.BobAt, scene.LineEnd) = (look, where * art, (look == GearArt.BobLook.Air ? where : where + tackle.Bobber.Knot(look)) * art);

        // one stretch of time: every frame she moves, then the line does, then it is drawn
        void Phase(string stage, double seconds, Action<float, float> each, Action then)
        {
            FishStage = stage;
            var last = 0f;
            _tween = CreateTween();
            _tween.TweenMethod(Callable.From<float>(t =>
            {
                if (!Live()) return;
                var dt = t - last;
                last = t;
                each(t, dt);
                line.Step(dt, Tip);
                scene.Bend = line.Bend;
                if (!line.Pinned) ShowLine();
                scene.Frame = Effects.Light ? 0 : (int)clock;
                water.Redraw();
            }), 0f, (float)seconds, seconds / speed);
            _tween.TweenCallback(Callable.From(() => { if (Live()) then(); }));
        }

        // what hangs in the air: the bobber at the line's end, or up the line from the catch
        void ShowLine()
        {
            var tip = Tip(line.Bend);
            var length = tip.DistanceTo(line.Mouth);
            var end = line.Mouth + (line.Length > 0f ? line.Along * 1.5f : Vector2.Zero);
            scene.Slack = Mathf.Clamp((line.Rope - length) * 0.3f, 0f, 9f);
            var up = line.Length > 0f ? Math.Min(BobAbove, length * 0.6f) / Math.Max(1f, length) : 0f;
            Bob(GearArt.BobLook.Air, FishingWindow.OnLine(end, tip, scene.Slack, up));
            scene.LineEnd = end * art;
            if (line.Length <= 0f || scene.Fish == null) return;
            // the picture hangs from its mouth; it faces left, so its length runs to the right (one drawn upright runs down)
            scene.FishAt = (line.Mouth + line.Along * line.Length / 2f) * art;
            scene.FishTurn = line.Along.Angle() - (scene.FishUpright ? Mathf.Pi / 2f : 0f);
        }

        void Begin()
        {
            if (!Live()) return;
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(SwingBody(right));
            swinger.HoldNothing();
            Hold(1f);
            _seatLeft = seatFoot;
            _sprite.ShowSeat(bucket, new Vector2(right ? BodySprite.WindowSize.X - seatFoot.X : seatFoot.X, seatFoot.Y), right, speed);

            (scene.Pond, scene.PondFoot, scene.Tackle, scene.Fist) = (ponds[0], pondFoot, tackle, BodySprite.Part("wieldpart_fist_00.png"));
            (scene.Fish, scene.Shadow, scene.Room, scene.WaterAt, scene.Bend, scene.Frame) = (null, null, null, null, 0f, 0);
            line.Hang(Tip(0f), BobRope);
            ShowLine();
            var her = _win.Position;
            var wide = BodySprite.WindowSize.X;
            var far = Mathf.CeilToInt(-reach) + 8;
            var box = new Rect2I(right ? her.X : her.X - far, her.Y, wide + far, BodySprite.WindowSize.Y + 8);
            water.Begin(box, her, wide, right, speed);

            var frame = 0;
            var bob = Math.Max(1, ponds.Length / 4);         // the float goes up or down four times a round
            _bobTween = CreateTween().SetLoops();
            _bobTween.TweenInterval(PondRound / ponds.Length);
            _bobTween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                scene.Pond = ponds[++frame % ponds.Length];
                if (afloat && frame % bob == 0) Bob(GearArt.BobLook.Sit, at + new Vector2(0, frame / bob % 2));
                water.Redraw();
            }));
            if (tackle.Moves && !Effects.Light)
            {
                _rodTween = CreateTween().SetLoops();
                _rodTween.TweenInterval(GearArt.FrameSeconds);
                _rodTween.TweenCallback(Callable.From(() => { if (Live()) { scene.Frame = (int)++clock; water.Redraw(); } }));
            }

            plan.Started?.Invoke();
            Phase("ready", 1.0, (_, _) => { }, CastOut);
        }

        void CastOut()
        {
            if (!Live()) return;
            FishCasts++;
            scene.Fish = null;
            plan.Cast?.Invoke();
            const float back = 0.24f, whip = 0.16f, go = back + 0.1f, fly = 0.5f;
            var from = Vector2.Zero;
            var target = at + tackle.Bobber.Knot(GearArt.BobLook.Air);
            var wet = false;
            Phase("cast", go + fly + 0.35, (t, _) =>
            {
                // back over her shoulder, then down
                Hold(t < back ? 1f + 0.28f * Mathf.Sin(t / back * Mathf.Pi / 2f) : Mathf.Lerp(1.28f, 0f, Mathf.Clamp((t - back) / whip, 0f, 1f)));
                if (t < go) return;
                if (!line.Pinned)
                {
                    from = line.Mouth;
                    line.Whip(-260f);                                        // its tip stays behind as the rod comes down
                    line.Load = 0f;
                }
                var f = Mathf.Min(1f, (t - go) / fly);
                line.Pin(from.Lerp(target, f) - new Vector2(0, Mathf.Sin(f * Mathf.Pi) * 16f));
                if (f < 1f) Bob(GearArt.BobLook.Air, line.Mouth);
                else
                {
                    if (!wet) water.Plop(surface, style, 0.45f, speed);
                    wet = true;
                    Bob(GearArt.BobLook.Sit, at + new Vector2(0, Mathf.Sin((t - go - fly) * 18f) > 0.3f ? 1 : 0));
                }
                scene.Slack = 3f + 3f * f;
            }, () =>
            {
                FishStage = "wait";
                afloat = true;
                Bob(GearArt.BobLook.Sit, at);
                (scene.Bend, scene.Slack) = (0f, 5f);
                water.Redraw();
                _tween = CreateTween();
                _tween.TweenInterval(Math.Max(0.2, plan.Wait()) / speed);
                _tween.TweenCallback(Callable.From(Bite));
            });
        }

        void Bite()
        {
            if (!Live()) return;
            afloat = false;
            Bob(GearArt.BobLook.Bite, at);
            water.BeginSplash(surface, style, speed);
            _strike = helped => Strike(helped);
            plan.Bite?.Invoke();
            line.Pin(at);
            // it nibbles: the rod's tip nods
            Phase("bite", Math.Max(0.1, plan.Window), (t, _) =>
            {
                line.Load = 3.5f * Math.Max(0f, Mathf.Sin(t * 13f));
                Bob(GearArt.BobLook.Bite, at + new Vector2(0, line.Load > 1f ? 1 : 0));
                scene.Slack = Mathf.MoveToward(scene.Slack, 1f, 0.3f);
            }, () => Strike(false));
        }

        void Strike(bool helped)
        {
            if (!Live() || _strike == null) return;
            _strike = null;
            _tween?.Kill();
            var got = plan.Strike(helped);
            if (Live()) Fight(got);
        }

        // it pulls this way and that under the water, the rod bends down to it, and she lifts it bit by bit
        void Fight(FishCatch got)
        {
            var alive = got.Fight > 0 || got.Picture == null;
            var seconds = alive ? Math.Max(0.6, got.Fight) : 0.65;
            var fish = got.Picture;
            var length = fish == null ? 20f : (got.Upright ? fish.GetHeight() : fish.GetWidth()) - 2f;
            var strong = 7.5f + Math.Min(5f, length * 0.12f);
            var x = 0f;
            scene.Shadow = fish ?? BodySprite.Part("fish_perch_00.png");
            scene.Slack = 0f;
            // the way it flies: everything between the pond and her
            var corner = surface + new Vector2(-24, -100) * art;
            scene.Room = new Rect2(corner, new Vector2(BodySprite.FrameToWindow(shoulder).X + 8 * art, surface.Y) - corner);
            var began = lift;
            Phase("fight", seconds, (t, dt) =>
            {
                var p = t / (float)seconds;
                var in_ = Math.Min(1f, t / 0.2f);
                var pull = alive ? Mathf.Sin(t * 7.3f) : 0f;
                Hold(Mathf.Lerp(began, 0.2f + 0.3f * p, in_) + (alive ? 0.07f * pull : 0f), alive ? new Vector2(Mathf.Round(Mathf.Sin(t * 23f) * 0.8f), Mathf.Round(Mathf.Sin(t * 31f) * 0.7f)) : default);
                line.Load = in_ * (strong + (alive ? 2.2f * pull : 2f * p));
                var was = x;
                x = alive ? (10f * Mathf.Sin(t * 5.2f) + 4f * Mathf.Sin(t * 9.1f)) * in_ : 0f;
                line.Pin(at + new Vector2(x, 0));
                Bob(GearArt.BobLook.Bite, at + new Vector2(Mathf.Round(x), 1));
                scene.ShadowAt = surface + new Vector2(x, 4f) * art;
                if (Math.Abs(x - was) > 0.01f) scene.ShadowRight = x > was;
                water.MoveSplash(x);
                clock += dt / GearArt.FrameSeconds * 1.5f;                   // a reel turns faster
            }, () =>
            {
                scene.Shadow = null;
                if (fish != null) { Fling(got, fish, x, length); return; }
                // the line goes light: the rod springs up, the bobber flies back at her
                water.EndSplash(0.8f);
                line.Fling(new Vector2(70, -190), 0f, 0.5f);
                line.Whip(-240f);
                got.Landed?.Invoke();
                var held = lift;
                Phase("fight", 1.7, (t, _) =>
                {
                    Hold(Mathf.Lerp(held, 1f, Math.Min(1f, t / 0.18f)));
                    line.Rope = Reel(line.Rope, t, 0.25f, BobRope);
                }, Next);
            });
        }

        // the line is slack until it is time to take it in
        float Reel(float rope, float t, float from, float to) =>
            t < from ? rope : Math.Min(rope, Mathf.Lerp(Math.Min(rope, Math.Max(to, Tip(line.Bend).DistanceTo(line.Mouth))), to, Mathf.Clamp((t - from) / 0.4f, 0f, 1f)));

        // up it comes: thrown over the rod's tip, caught by the line, and swinging until it hangs still
        void Fling(FishCatch got, Texture2D fish, float x, float length)
        {
            var alive = got.Fight > 0;
            var held = lift;
            // so that its mouth just clears the tip of the raised rod
            var over = tackle.TipFrom(BodySprite.FrameToWindow(SwingRig.Blend(low, high, Shown).Grip) / art, Mathf.Lerp(RodLow, RodUp, Shown)) + new Vector2(-9, -24);
            var from = at + new Vector2(x, 0);
            var up = Mathf.Sqrt(2f * FishLine.Gravity * Math.Max(10f, from.Y - over.Y));
            var top = up / FishLine.Gravity;
            line.Pin(from);
            line.Fling(new Vector2((over.X - from.X) / top, -up), length, 1.6f + length * 0.07f);
            line.Lash(alive ? 45f : 20f);
            water.EndSplash(1.3f + Math.Min(0.6f, length / 60f));
            (scene.Fish, scene.FishScale, scene.FishUpright, scene.WaterAt) = (fish, 1f, got.Upright, surface.Y);
            ShowLine();
            var (told, lash, drip) = (false, top + 0.5f, 0f);
            var side = 1f;
            Phase("fling", 0.35 + Math.Max(got.HoldSeconds, top + 1.2), (t, dt) =>
            {
                Hold(t < 0.2f ? Mathf.Lerp(held, 1.2f, Mathf.Sin(t / 0.2f * Mathf.Pi / 2f)) : Mathf.Lerp(1.2f, Shown, Mathf.SmoothStep(0f, 1f, Mathf.Clamp((t - 0.25f) / 0.6f, 0f, 1f))));
                line.Rope = Reel(line.Rope, t, top, Mathf.Clamp(HangLow - length, HangShort, HangRope));
                if (t < top + 0.4f) clock += dt / GearArt.FrameSeconds * 2f;
                if (!told && t >= 0.35f) 
                {
                    told = true;
                    if (got.Chest is { } chest) { _dueChest = chest; chest.Unearthed?.Invoke(); }
                    got.Landed?.Invoke();
                    if (!Live()) return;
                }
                if (alive && t >= lash)
                {
                    line.Lash(side * (40f + 130f * Mathf.Exp(-(t - top) / 1.3f)));
                    side = -side;
                    lash = t + (float)GD.RandRange(0.22, 0.4) + Math.Min(0.8f, (t - top) * 0.25f);
                }
                if ((drip += dt) > 0.05f && t < 1.6f) { drip = 0f; water.Drip((line.Mouth + line.Along * (float)GD.RandRange(0.3, 1.0) * length) * art); }
                scene.FishWag = !alive || got.Upright ? 0f : Mathf.Sin(t * 21f) * (1f + 2.6f * Mathf.Exp(-Math.Max(0f, t - top) / 1.1f));
                if (scene.WaterAt != null && Math.Max(line.Mouth.Y, line.Tail.Y) < at.Y - 1f) scene.WaterAt = null;
            }, () =>
            {
                line.Drop();
                if (got.Chest is { } chest) SetDown(chest, fish);
                else if (got.Released) Release(got, fish);
                else Keep(got);
            });
        }

        // with a flick of the rod it swings over to her and into the pouch
        void Keep(FishCatch got)
        {
            var from = scene.FishAt;
            var turn = scene.FishTurn;
            (scene.FishWag, scene.WaterAt) = (0f, null);
            line.Whip(-90f);
            Phase("keep", 0.45, (t, dt) =>
            {
                var f = t / 0.45f;
                Hold(Mathf.Lerp(Shown, 1f, f) + 0.15f * Mathf.Sin(f * Mathf.Pi));
                line.Rope = Math.Max(BobRope, line.Rope - 48f * dt);
                scene.FishAt = from.Lerp(pocket, f * f * 0.5f + f * 0.5f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 24f * art);
                scene.FishTurn = turn + f * Mathf.Pi * 0.8f;
                scene.FishScale = 1f - 0.75f * f * f;
            }, () => { scene.Fish = null; Given(got); });
        }

        // a chest is too big for the pouch: down it goes beside her, she packs up and turns to it
        void SetDown(DigPlan chest, Texture2D picture)
        {
            var from = scene.FishAt;
            var turn = scene.FishTurn;
            var spot = BodySprite.FrameToWindow(new Vector2(shoulder.X - 34, feet)) - new Vector2(0, picture.GetHeight() * art / 2f);
            line.Whip(-60f);
            Phase("chest", 0.7, (t, _) =>
            {
                var f = Mathf.SmoothStep(0f, 1f, Math.Min(1f, t / 0.5f));
                Hold(Mathf.Lerp(Shown, 1f, f));
                scene.FishAt = new Vector2(Mathf.Lerp(from.X, spot.X, f), Mathf.Lerp(from.Y, spot.Y, f * f)) + (t > 0.5f ? new Vector2(0, -6f * Mathf.Sin((t - 0.5f) / 0.2f * Mathf.Pi)) : Vector2.Zero);
                scene.FishTurn = turn * (1f - f);
            }, () => Pack("chest", () =>
            {
                var at = new Vector2(right ? BodySprite.WindowSize.X - spot.X : spot.X, spot.Y);
                PackUp();
                _sprite.SetFindFx(chest.Glow, 0);
                _sprite.ShowFind(picture, at);
                _sprite.FindRegion(at, at);
                Turn(right, true, () =>
                {
                    if (!Live()) return;
                    _dueChest = null;
                    FinishFish(plan);
                    if (!OpenCaught(chest, at, right)) { _sprite.HideFind(); chest.Ended?.Invoke(false); }
                });
            }));
        }

        // off the hook it leaps, turns over and dives back in head first
        void Release(FishCatch got, Texture2D fish)
        {
            var from = scene.FishAt;
            var turn = scene.FishTurn;
            var down = got.Upright ? 0f : -Mathf.Pi * 0.4f;
            var deep = surface + new Vector2(-4, Math.Max(fish.GetWidth(), fish.GetHeight()) * 0.6f) * art;
            var wet = false;
            line.Whip(-120f);
            Phase("release", 0.85, (t, dt) =>
            {
                var f = t / 0.85f;
                Hold(Mathf.Lerp(Shown, 1f, f));
                line.Rope = Math.Max(BobRope, line.Rope - 30f * dt);
                scene.FishAt = new Vector2(Mathf.Lerp(from.X, deep.X, f), Mathf.Lerp(from.Y, deep.Y, f * f)) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 22f * art);
                scene.FishTurn = Mathf.Lerp(turn, down, Mathf.SmoothStep(0f, 1f, Math.Min(1f, f * 1.25f)));
                scene.FishWag = got.Upright ? 0f : Mathf.Sin(t * 24f) * 2f;
                scene.WaterAt = surface.Y;
                if (!wet && scene.FishAt.Y > surface.Y - 8f * art) { wet = true; water.Plop(surface + new Vector2(-4, 0) * art, style, 1.3f, speed); }
            }, () => { (scene.Fish, scene.FishWag, scene.WaterAt) = (null, 0f, null); Given(got); });
        }

        // the thanks: it rises out of the pond, she has a look, and it goes into her pouch
        void Given(FishCatch got)
        {
            scene.Room = got.Gift == null ? null : scene.Room;
            Phase("gift", 0.6, (_, _) => { }, () =>
            {
                if (got.Gift is not { } gift) { Next(); return; }
                var shown = surface + new Vector2(14, -34) * art;
                (scene.Fish, scene.FishAt, scene.FishTurn, scene.FishScale) = (gift, surface, 0f, 1f);
                (scene.FishUpright, scene.WaterAt) = (true, surface.Y);
                got.Given?.Invoke();
                water.Plop(surface, style, 0.8f, speed);
                Phase("gift", 2.4, (t, _) =>
                {
                    var f = Mathf.SmoothStep(0f, 1f, Math.Min(1f, t / 0.6f));
                    scene.FishAt = surface.Lerp(shown, f) + new Vector2(0, t > 0.6f ? Mathf.Round(Mathf.Sin((t - 0.6f) * 3.5f)) * art : 0f);
                    if (f >= 1f) scene.WaterAt = null;
                }, () => Phase("gift", 0.45, (t, _) =>
                {
                    var f = t / 0.45f;
                    scene.FishAt = shown.Lerp(pocket, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 20f * art);
                    scene.FishScale = 1f - 0.7f * f;
                }, () => { scene.Fish = null; Phase("gift", 0.4, (_, _) => { }, Next); }));
            });
        }

        void Next()
        {
            scene.Room = null;
            if (FishCasts < plan.Casts) { CastOut(); return; }
            Pack("pack", () => { PackUp(); Turn(right, true, () => FinishFish(plan)); });
        }

        // still on her bucket she winds the line in and puts the rod away
        void Pack(string stage, Action then)
        {
            water.PutRodAway(speed);
            Phase(stage, FishingWindow.RodAwaySeconds, (_, _) => { }, then);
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

    /// <param name="carriedOff">She was cut short: her bucket stays behind where it stood, instead of going along with her window.</param>
    void PackUp(bool carriedOff = false)
    {
        _bobTween?.Kill();
        _rodTween?.Kill();
        (_bobTween, _rodTween) = (null, null);
        FishStage = "";
        _strike = null;
        var speed = Math.Max(0.1f, FishSpeed);
        Water?.Leave(speed);
        if (!carriedOff) _sprite.SeatAway(speed);
        else if (_sprite.SeatShowing)
        {
            _sprite.HideSeat();
            Water?.LeaveSeat(BodySprite.Part("fish_bucket_00.png")!, _seatLeft, speed);
        }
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
        TakeRod();
        UpdateAnimation();
        ScheduleWander();
        plan.Ended?.Invoke(true);
    }

    void EndFish()
    {
        if (!_fishing) { _sprite.HideSeat(); return; }         // (still sinking away as she goes on to something else)
        _fishing = false;
        var plan = _fish;
        _fish = null;
        PackUp(true);
        TakeRod();
        plan?.Ended?.Invoke(false);
        if (_dueChest is not { } due) return;
        _dueChest = null;
        due.Ended?.Invoke(false);                    // she never got to open it, but what is in it is hers
    }
}
