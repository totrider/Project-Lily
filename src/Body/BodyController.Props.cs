using System;
using Godot;

namespace Lily.Body;

// Props: the small things she keeps in her pouch (what she dug up and kept). She turns to the side, takes one out with the
// ordinary pouch reach (the generic "thing" row of the pouch rig; the picture is the find's own), holds it up on her hand while
// she says something about it, puts it back and turns to the front again. Or, on the ground, she throws it instead: a wind-up
// and a throw with the same arm rig, the thing flies in a window of its own (PropWindow), bounces and comes to rest, and she
// walks over and pockets it again. Which thing, whether she throws it and what she says is the caller's (the Brain): this file
// is the moves. Every interruption (a grab, a fall, hiding her) ends it at once through StopTween.
public partial class BodyController
{
    /// <summary>The pouch rig's row for any small thing (Art/Pipeline/lily_pouch.py ITEMS).</summary>
    const string PropItem = "thing";

    /// <summary>
    /// One look at a thing from her pouch: its picture, how long she holds it up (seconds); <see cref="Shown"/> is called when it is
    /// out and held up, <see cref="Ended"/> when it is back in the pouch and she faces the front (true) or she was cut short (false).
    /// With <see cref="Throw"/> (on the ground only) she throws it after the look: <see cref="Thrown"/> when it leaves her hand,
    /// <see cref="Fetched"/> when she has walked over and it is in her pouch again; <see cref="Landed"/> when it comes to rest.
    /// With a <see cref="Popper"/> it is a party popper, and she fires it.
    /// With a <see cref="Post"/> it is a signpost, and she sets it up in front of her instead of putting it back.
    /// With a <see cref="Release"/> it is a paper lantern, and she lets it fly.
    /// </summary>
    public sealed record PropPlan(Texture2D Picture, double HoldSeconds, Action? Shown = null, Action<bool>? Ended = null,
        bool Throw = false, Action? Thrown = null, Action? Fetched = null, Action? Landed = null,
        PopperShot? Popper = null, PostPlan? Post = null, ReleasePlan? Release = null);

    /// <summary>Something that floats: after the look she lifts it up and lets go of it. <see cref="Prepare"/> comes as she holds it up,
    /// <see cref="LetGo"/> as it leaves her hand; both get the desktop spot of its middle there.</summary>
    public sealed record ReleasePlan(Action<Vector2> Prepare, Action<Vector2> LetGo);

    const float ReleaseArm = 62f;                                        // how high her arm is when she lets go (degrees)

    /// <summary>Setting up a signpost: which way she faces, where she holds it (art px in the picture), how far below that its foot is;
    /// <see cref="Prepare"/> gets the place on the ground and how high above it the foot is when she lets go (desktop px), about a second
    /// before <see cref="LetGo"/>.</summary>
    public sealed record PostPlan(bool Right, Vector2 Grip, float FootBelow, Action<Vector2I, float> Prepare, Action LetGo);

    const float PostArm = -50f;                                          // how low her arm is when she lets go of it (degrees)

    /// <summary>
    /// A party popper: she turns to the side <see cref="Target"/> (desktop px) is on, points it there, holds still for <see cref="Wait"/>
    /// seconds and pulls the string. <see cref="Aimed"/> and <see cref="Popped"/> get the desktop spot of its mouth; it is
    /// <see cref="Spent"/> from then on, and she looks after what came out for the plan's hold.
    /// </summary>
    public sealed record PopperShot(Vector2 Target, Texture2D Spent, double Wait, Action<Vector2> Aimed, Action<Vector2> Popped);

    bool _propping;
    PropPlan? _prop;
    PropWindow? _propWin;
    bool _propArmsDone, _propRested;
    double _lastProp = -1e9;

    /// <summary>True from the turn to the side until the thing is back in her pouch and she faces the front.</summary>
    public bool Propping => _propping;
    /// <summary>True while the thing is out of the pouch and held up.</summary>
    public bool PropHeldUp { get; private set; }
    /// <summary>The thrown thing's window (null until the first throw), for the self-test.</summary>
    public PropWindow? PropFlight => _propWin;
    /// <summary>How far and how high she throws: sideways and upward speed (px/s), each drawn between the two.</summary>
    public (float Min, float Max) ThrowSideSpeed { get; set; } = (160f, 280f);
    public (float Min, float Max) ThrowUpSpeed { get; set; } = (600f, 780f);
    /// <summary>How long she watches the thing lie there before she goes to get it (seconds).</summary>
    public double ThrowWatchSeconds { get; set; } = 0.5;
    /// <summary>How much faster than her stroll she goes to get it.</summary>
    public float ThrowFetchSpeed { get; set; } = 1.8f;

    /// <summary>Chance that a pause (on the ground or on a window) becomes a look at something from her pouch, and how long she leaves it between looks (seconds).</summary>
    public double PropChance { get; set; } = 0.05;
    public double PropCooldown { get; set; } = 240;
    /// <summary>Asked when the dice say so: the Brain picks the thing and calls <see cref="ShowProp"/>; true if she started.</summary>
    public Func<bool>? PropOnWander { get; set; }
    /// <summary>Asked at every pause, before the dice: something that waits for her to take it out now; true if she started.</summary>
    public Func<bool>? PropFirst { get; set; }
    /// <summary>Playback speed of the whole thing (1 = as designed; the self-test speeds it up).</summary>
    public float PropSpeed { get; set; } = 1f;

    bool PropDue => PropOnWander != null && Time.GetTicksMsec() / 1000.0 - _lastProp >= PropCooldown;

    /// <summary>A pause in her roaming: now and then she takes something out to look at. True if she started.</summary>
    bool PropOnPause() => PropFirst?.Invoke() == true || PropDue && GD.Randf() < PropChance && PropOnWander!();

    /// <summary>She takes the thing out of her pouch where she stands, holds it up, and puts it back. False if she cannot right now or has no pouch art.</summary>
    public bool ShowProp(PropPlan plan)
    {
        if (!CanAct || _propping || _walking || _turning || _chaseActive || _leapActive || _tumbleActive
            || _sprite.Rig is not { HasPouch: true } rig || !_sprite.HasAnimation("shootbody_side")) return false;
        var size = plan.Picture.GetSize();
        rig.AddPouchItem(PropItem, plan.Picture, plan.Post is { } held ? held.Grip : plan.Popper != null ? BowRig.PopperGrip : new Vector2(size.X / 2f, size.Y - 2f));       // it sits on her hand
        if (!rig.HasPouchItem(PropItem)) return false;                   // (no "thing" row in the pouch rig: the sprites are older than this)
        StopTween();
        _wander.Stop();
        _propping = true;
        _prop = plan;
        _lastProp = Time.GetTicksMsec() / 1000.0;
        var speed = Math.Max(0.1f, PropSpeed);
        var right = plan.Post is { } way ? way.Right : plan.Popper is { } shot ? shot.Target.X >= _win.Position.X + _win.Size.X / 2f : GD.Randf() < 0.5f;
        var aim = rig.ReadyAim(PropItem);

        TakeOut(PropItem, right, () => aim, speed, () =>
        {
            if (!_propping || _prop != plan) return;
            _pouching = true;                                            // she holds it up
            PropHeldUp = true;
            plan.Shown?.Invoke();
            if (plan.Post is { } post)
            {
                var low = (Vector2)_win.Position + _sprite.RigPointInWindow(rig.ReadyGrip(Mathf.DegToRad(PostArm)));
                var ground = UsableRect().End.Y;
                post.Prepare(new Vector2I(Mathf.RoundToInt(low.X), ground), Math.Max(0, ground - low.Y - post.FootBelow * BodySprite.ArtScale));
            }
            plan.Release?.Prepare(ReleaseSpot(plan, rig));
            _tween = CreateTween();
            if (plan.Popper is { } popper) FirePopper(plan, popper, rig, right, aim, speed);
            else
                _tween.TweenInterval(Math.Max(0.2, plan.HoldSeconds) / speed);
            _tween.Finished += () =>
            {
                if (!_propping || _prop != plan) return;
                PropHeldUp = false;
                if (plan.Post is { } sign) { SetUpPost(plan, sign, rig, right, aim, speed); return; }
                if (plan.Release is { } release) { LetFly(plan, release, rig, right, aim, speed); return; }
                if (plan.Throw && State == BodyState.Ground && ThrowProp(plan, rig, right, aim, speed)) return;
                PutBack(PropItem, right, aim, speed, () =>
                {
                    _pouching = true;                                    // until she faces the front again
                    Turn(right, true, () =>
                    {
                        _pouching = false;
                        if (!_propping || _prop != plan) return;
                        _propping = false;
                        _prop = null;
                        UpdateAnimation();
                        ScheduleWander();
                        plan.Ended?.Invoke(true);
                    });
                });
            };
        });
        return true;
    }

    /// <summary>Adds the shot to the running tween: she aims, takes the string, pulls it, and holds the thing out again.</summary>
    void FirePopper(PropPlan plan, PopperShot popper, BowRig rig, bool right, float ready, float speed)
    {
        Vector2 Desktop(Vector2 framePoint) => (Vector2)_win.Position + _sprite.RigPointInWindow(framePoint);
        // from her hand to the target; past straight up or far down she does not bend, the shot does
        var aim = 0f;
        for (var i = 0; i < 3; i++)                                      // (her hand's place depends on the aim, a little)
        {
            var way = popper.Target - Desktop(rig.PopperPose(aim).Grip);
            aim = Math.Max(Mathf.DegToRad(-40f), Mathf.Atan2(-way.Y, Math.Max(0f, right ? way.X : -way.X)));
        }
        var (grip, points) = rig.PopperPose(aim);
        Vector2 Mouth() => Desktop(grip + points * BowRig.PopperMouth);
        var (keys, aimed, bang) = rig.PopperKeys(rig.FetchKeys(PropItem, right, ready)[^1], aim, (float)popper.Wait, (float)Math.Max(0.2, plan.HoldSeconds));
        var total = BowRig.Seconds(keys);
        var show = Callable.From<float>(t => rig.ApplyFetch(keys, t));
        rig.BeginFetch(PropItem, keys, 0f);
        _tween!.TweenMethod(show, 0f, aimed, aimed / speed);
        _tween.TweenCallback(Callable.From(() => { if (_propping && _prop == plan) popper.Aimed(Mouth()); }));
        _tween.TweenMethod(show, aimed, bang, (bang - aimed) / speed);
        _tween.TweenCallback(Callable.From(() =>
        {
            if (!_propping || _prop != plan) return;
            rig.AddPouchItem(PropItem, popper.Spent, BowRig.PopperGrip);
            rig.BeginFetch(PropItem, keys, bang);                        // the same pose, the empty tube
            LandSquash(0.6f);
            popper.Popped(Mouth());
        }));
        _tween.TweenMethod(show, bang, total, (total - bang) / speed);
    }

    /// <summary>She lowers it in front of her, lets go (it drops into the ground), gives a little with it, and turns to the front.</summary>
    void SetUpPost(PropPlan plan, PostPlan post, BowRig rig, bool right, float aim, float speed)
    {
        var fetch = rig.FetchKeys(PropItem, right, aim);
        var ready = fetch[^1];
        BowRig.PouchKey Arm(float degrees, float seconds, string ease, string hold) =>
            ready with { Near = rig.ReadyGrip(Mathf.DegToRad(degrees)), Seconds = seconds, Ease = ease, Hold = hold, Angle = 0f, Sparkle = false, Dip = false, Behind = false };
        var keys = new[]
        {
            ready,
            Arm(15f, 0.2f, "out", "near"),                               // up a little,
            Arm(PostArm, 0.16f, "in", "near"),                           // and down with it
            Arm(PostArm - 10f, 0.18f, "out", ""),                        // her hand is empty
            fetch[0] with { Seconds = 0.26f, Ease = "inout" },
        };
        PlayLetGo(plan, rig, right, keys, keys[1].Seconds + keys[2].Seconds, speed, () =>
        {
            post.LetGo();
            LandSquash(0.5f);
        });
    }

    /// <summary>Where the middle of a thing she lets fly is as it leaves her hand (desktop px).</summary>
    Vector2 ReleaseSpot(PropPlan plan, BowRig rig) => (Vector2)_win.Position + _sprite.RigPointInWindow(rig.ReadyGrip(Mathf.DegToRad(ReleaseArm)))
        + new Vector2(0, (2 - plan.Picture.GetHeight() / 2f) * BodySprite.ArtScale);      // (it sits on her hand)

    /// <summary>She lifts it up slowly, opens her hand, and it is gone; her arm stays up a moment, then she turns to the front.</summary>
    void LetFly(PropPlan plan, ReleasePlan release, BowRig rig, bool right, float aim, float speed)
    {
        var fetch = rig.FetchKeys(PropItem, right, aim);
        var ready = fetch[^1];
        BowRig.PouchKey Arm(float degrees, float seconds, string ease, string hold) =>
            ready with { Near = rig.ReadyGrip(Mathf.DegToRad(degrees)), Seconds = seconds, Ease = ease, Hold = hold, Angle = 0f, Sparkle = false, Dip = false, Behind = false };
        var keys = new[]
        {
            ready,
            Arm(ReleaseArm, 0.55f, "inout", "near"),
            Arm(ReleaseArm + 6f, 0.7f, "out", ""),
            fetch[0] with { Seconds = 0.35f, Ease = "inout" },
        };
        PlayLetGo(plan, rig, right, keys, keys[1].Seconds, speed, () => release.LetGo(ReleaseSpot(plan, rig)));
    }

    /// <summary>Plays these arm poses; <paramref name="letGo"/> seconds in, the thing leaves her hand (<paramref name="then"/>). After them she turns to the front.</summary>
    void PlayLetGo(PropPlan plan, BowRig rig, bool right, BowRig.PouchKey[] keys, float letGo, float speed, Action then)
    {
        var total = BowRig.Seconds(keys);
        _pouching = true;
        rig.BeginFetch(PropItem, keys, 0f);
        var show = Callable.From<float>(t => rig.ApplyFetch(keys, t));
        _tween = CreateTween();
        _tween.TweenMethod(show, 0f, letGo, letGo / speed);
        _tween.TweenCallback(Callable.From(() =>
        {
            if (_propping && _prop == plan) then();
        }));
        _tween.TweenMethod(show, letGo, total, (total - letGo) / speed);
        _tween.Finished += () =>
        {
            if (!_propping || _prop != plan) return;
            Turn(right, true, () =>
            {
                rig.PouchMode = false;
                _pouching = false;
                FinishProp(plan);
            });
        };
    }

    PropWindow PropFlightWindow()
    {
        if (_propWin != null) return _propWin;
        _propWin = new PropWindow(BodySprite.ArtScale);
        AddChild(_propWin);
        _propWin.Open(_win.Position);                                    // shown once, tiny and held; never hidden again (see PropWindow)
        return _propWin;
    }

    /// <summary>
    /// She holds the thing out: her arm swings back over her shoulder and forward, and at the top of the swing the thing leaves her
    /// hand and flies on in its own window. Her arms come down, she turns to the front, and once it lies still she goes to get it.
    /// </summary>
    bool ThrowProp(PropPlan plan, BowRig rig, bool right, float aim, float speed)
    {
        var usable = UsableRect();
        var side = right ? 1f : -1f;
        var size = plan.Picture.GetSize() * BodySprite.ArtScale;
        var fetch = rig.FetchKeys(PropItem, right, aim);
        var ready = fetch[^1];
        BowRig.PouchKey Arm(float degrees, float seconds, string ease, string hold, float angle) =>
            ready with { Near = rig.ReadyGrip(Mathf.DegToRad(degrees)), Seconds = seconds, Ease = ease, Hold = hold, Angle = angle, Sparkle = false, Dip = false, Behind = false };
        var let = Arm(48f, 0.09f, "in", "near", 20f);                    // where it leaves her hand: forward and up
        var keys = new[]
        {
            ready,
            Arm(150f, 0.24f, "out", "near", -50f),                       // back over her shoulder
            let,
            Arm(-30f, 0.11f, "out", "", 0f),                             // the arm follows through, empty
            fetch[0] with { Seconds = 0.26f, Ease = "inout" },           // and comes down to her side
        };
        var untilLet = keys[1].Seconds + keys[2].Seconds;
        var total = BowRig.Seconds(keys);

        // the window for the flight: this screen's width around her, from well above her head down to the ground
        var hand = (Vector2)_win.Position + _sprite.RigPointInWindow(let.Near);
        var ground = usable.End.Y;
        var x0 = Math.Max(usable.Position.X, (int)(hand.X - (right ? 120 : 700) * K));
        var x1 = Math.Min(usable.End.X, (int)(hand.X + (right ? 700 : 120) * K));
        var top = Math.Max(usable.Position.Y, (int)(hand.Y - 340 * K));
        if (x1 - x0 < 200 || ground - top < 120) return false;           // no room to throw here
        var flight = PropFlightWindow();
        flight.Begin(new Rect2I(x0, top, x1 - x0, ground - top + 4));

        _pouching = true;
        _propArmsDone = false;
        _propRested = false;
        rig.BeginFetch(PropItem, keys, 0f);
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t => rig.ApplyFetch(keys, t)), 0f, untilLet, untilLet / speed);
        _tween.TweenCallback(Callable.From(() =>
        {
            if (!_propping || _prop != plan) return;
            var from = (Vector2)_win.Position + _sprite.RigPointInWindow(let.Near) + new Vector2(0, -size.Y / 2f + 2 * BodySprite.ArtScale);
            var velocity = new Vector2(side * (float)GD.RandRange(ThrowSideSpeed.Min, ThrowSideSpeed.Max) * K, -(float)GD.RandRange(ThrowUpSpeed.Min, ThrowUpSpeed.Max) * K);
            flight.Throw(plan.Picture, from, velocity, ground, at =>
            {
                if (!_propping || _prop != plan) return;
                _propRested = true;
                plan.Landed?.Invoke();                                   // (a die has come to rest: read the number)
                if (_propArmsDone) FetchProp(plan);
            });
            plan.Thrown?.Invoke();
        }));
        _tween.TweenMethod(Callable.From<float>(t => rig.ApplyFetch(keys, t)), untilLet, total, (total - untilLet) / speed);
        _tween.Finished += () =>
        {
            if (!_propping || _prop != plan) return;
            Turn(right, true, () =>
            {
                rig.PouchMode = false;
                _pouching = false;
                if (!_propping || _prop != plan) return;
                UpdateAnimation();
                _propArmsDone = true;
                if (_propRested) FetchProp(plan);
            });
        };
        return true;
    }

    /// <summary>The thing lies still and she faces the front: a moment's look, then she walks over to it and it goes into her pouch.</summary>
    void FetchProp(PropPlan plan)
    {
        if (_propWin is not { Resting: true } flight) { FinishProp(plan); return; }
        _tween = CreateTween();
        _tween.TweenInterval(ThrowWatchSeconds / Math.Max(0.1f, PropSpeed));
        _tween.Finished += () =>
        {
            if (!_propping || _prop != plan || State != BodyState.Ground) return;
            var usable = UsableRect();
            var from = _win.Position.X;
            var to = Mathf.Clamp(Mathf.RoundToInt(flight.Thing.X) - _win.Size.X / 2, usable.Position.X, usable.End.X - _win.Size.X);
            void Pocket()
            {
                if (!_propping || _prop != plan) return;
                _wander.Stop();                                          // (the walk set her roaming timer going again)
                // into the pouch on her right hip (the viewer's left when she faces the front), as a find does after a dig
                var hip = (Vector2)_win.Position + new Vector2(BodySprite.WindowSize.X / 2f - 22f * K, BodySprite.FeetY - 76f * K);
                flight.PickUp(hip, 0.3 / Math.Max(0.1f, PropSpeed), () =>
                {
                    if (!_propping || _prop != plan) return;
                    LandSquash(0.35f);
                    plan.Fetched?.Invoke();
                    FinishProp(plan);
                });
            }
            if (Math.Abs(to - from) < 24) { Pocket(); return; }
            WalkWithTurn(to > from, from, to, usable.Position.X, usable.End.X - _win.Size.X, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, Pocket, speed: ThrowFetchSpeed);
        };
    }

    void FinishProp(PropPlan plan)
    {
        if (!_propping || _prop != plan) return;
        _propping = false;
        _prop = null;
        _propWin?.End();
        UpdateAnimation();
        ScheduleWander();
        plan.Ended?.Invoke(true);
    }

    /// <summary>The place on the desktop of the thing she is showing (over her head, or held out on her hand), or null: her speech bubble keeps off it.</summary>
    public Rect2I? ShownThing()
    {
        if (_pullShown != null) return _pullShown;
        if (FindLift > 0 && (_sprite.FindShowing || AloftWide))
        {
            var gap = Math.Min(8, FindLift);                             // (the lift goes this much higher than the thing's top)
            return new Rect2I(_win.Position + new Vector2I(0, BodySprite.FeetY - BodySprite.Headroom - FindLift + gap), new Vector2I(BodySprite.WindowSize.X, Math.Max(1, FindLift - gap)));
        }
        if (!PropHeldUp || _prop is not { Post: null, Popper: null } plan || !_sprite.TryGetHand(out var hand)) return null;
        var size = plan.Picture.GetSize() * BodySprite.ArtScale;         // it sits on her hand
        var corner = (Vector2)_win.Position + hand + new Vector2(-size.X / 2f, 2 * BodySprite.ArtScale - size.Y);
        return new Rect2I((Vector2I)corner.Floor(), (Vector2I)size.Ceil()).Grow(4);
    }

    /// <summary>Ends a look or a throw at once (called for every interruption, through StopTween): the thing is simply back in her pouch.</summary>
    void EndProp()
    {
        if (!_propping) return;
        _propping = false;
        PropHeldUp = false;
        _propWin?.End();
        var plan = _prop;
        _prop = null;
        plan?.Ended?.Invoke(false);
    }

    /// <summary>The user asked for it: a stroll is cut short for it, anything bigger she is doing is left alone.</summary>
    public bool AskedShowProp(PropPlan plan)
    {
        if (!CanAct || _chaseActive || _leapActive || _tumbleActive) return false;
        if (_walking || _turning) { StopTween(); UpdateAnimation(); }
        return ShowProp(plan);
    }

    /// <summary>Debug: she takes the thing out now, whatever the dice and the cooldown say.</summary>
    public string DebugShowProp(PropPlan plan)
    {
        if (!DebugReady(out var why)) return why;
        return ShowProp(plan) ? "she takes it out of her pouch, holds it up and puts it back" : "she cannot right now (or the pouch art is missing: run make_sprites)";
    }
}
