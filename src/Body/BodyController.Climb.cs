using System;
using Godot;

namespace Lily.Body;

// Up the beanstalk (Brain.Beanstalk.cs runs it, Beanstalk.cs is the stalk and its cloud). She walks up to the coiled plant and touches
// it: so far she can be picked up as ever. From there it is a scene until she has put away what she found: it shoots up, she climbs
// it hand over hand into the cloud (her climb frames show her from behind, in whatever she wears), is up there for a while, slides
// down again and holds up her find. Tugged at, she hangs on and the stalk sways.
public partial class BodyController
{
    /// <summary>
    /// <see cref="There"/> = the plant still waits. <see cref="Moment"/>: "touch", "sprung" (the stalk stands where the plant was), "climb", "top",
    /// "down", "landed" (returns what she holds up), "kept", "wither". <see cref="Aloft"/> = seconds she is in the cloud. <see cref="Ended"/>(false) = cut short.
    /// </summary>
    public sealed record ClimbPlan(Beanstalk Stalk, Func<bool> There, Func<string, Texture2D?> Moment, double Aloft, Action<bool> Ended);

    ClimbPlan? _climb;

    /// <summary>What she is doing at the stalk: "" , "walk", "touch", "climb", "aloft", "slide" or "show".</summary>
    public string Climbing { get; private set; } = "";
    public bool HasClimb => _sprite.HasAnimation("climb") && _sprite.HasAnimation("climb_down");

    const float ClimbBeside = 50;             // art px from the stalk's middle to hers, standing beside it
    const float ClimbRate = 67;               // art px per second at which her hands do not slide (lily_climb.py: RISE * FPS; its fps is in animations.json)

    /// <summary>She goes up. False if she cannot right now.</summary>
    public bool ClimbStalk(ClimbPlan plan)
    {
        var usable = UsableRect();
        var foot = plan.Stalk.Foot;
        var art = BodySprite.ArtScale;
        var wide = BodySprite.WindowSize.X;
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null || !HasClimb || !plan.Stalk.Loaded
            || foot.X < usable.Position.X || foot.X >= usable.End.X) return false;
        float Beside(int side) => foot.X + side * ClimbBeside * art - wide / 2f;
        var from = CentreX < foot.X ? -1 : 1;
        if (!RoomToStand(foot, Beside(from))) from = -from;
        var target = Math.Clamp((int)Beside(from), usable.Position.X, Math.Max(usable.Position.X, usable.End.X - wide));

        StopTween();
        _wander.Stop();
        _planting = true;
        _climb = plan;
        Climbing = "walk";
        var speed = Math.Max(0.1f, PlantSpeed);
        var stalk = plan.Stalk;
        bool Live() => _climb == plan;
        void Then(Action what) => _tween!.TweenCallback(Callable.From(() => { if (Live()) what(); }));
        void Over(double seconds, Action<float> what) => _tween!.TweenMethod(Callable.From<float>(f => { if (Live()) what(f); }), 0f, 1f, seconds / speed);
        void Wait(double seconds) => _tween!.TweenInterval(seconds / speed);

        void Arrive(int waits)
        {
            if (!Live() || State != BodyState.Ground) return;
            _wander.Stop();
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => Arrive(waits - 1); return; }
            _win.Position = new Vector2I(target, _win.Position.Y);
            _tending = true;                                              // (UpdateAnimation leaves her poses alone from here)
            Turn(from < 0, false, Touch);
        }

        void Touch()
        {
            if (!Live()) return;
            if (!plan.There() || !BeginScene(new Scene("beanstalk", 60 / speed + plan.Aloft / speed + 20,
                    down => { if (down) stalk.Shake(9); },
                    () => EndClimb(false)))) { GiveUp(); return; }
            Climbing = "touch";
            plan.Moment("touch");
            var gone = false;                                             // the stalk is up and she has turned round to look
            stalk.Begin(foot, usable.Position.Y, () =>
            {
                if (!Live()) return;
                plan.Moment("sprung");
                stalk.Shoot(0.9, () => { if (Live() && !gone) { gone = true; Turn(from < 0, true, Look); } });
            });
        }

        void Look()
        {
            if (!Live()) return;
            _sprite.Play("idle");
            _tween = CreateTween();
            Wait(1.6);                                                    // my, it is tall
            Then(GoUp);
        }

        void GoUp()
        {
            var ground = _win.Position.Y;
            float On(float y) => stalk.XAt(y + BodySprite.WindowSize.Y / 2f) - wide / 2f;
            var start = (float)_win.Position.X;
            var low = ground - 10 * art;                                  // her feet are off the ground
            var high = stalk.CloudLine - (BodySprite.FeetY + 12 * art);   // and here the last of her is in the cloud
            Perch = Lily.Platform.WindowId.None;
            SetState(BodyState.Hopping);
            plan.Moment("climb");
            Climbing = "climb";
            var way = Math.Max(1, low - high);
            var hurry = Math.Clamp(way / (ClimbRate * art) / 6.5f, 1f, 2.2f);      // a tall screen takes her hardly longer
            _sprite.SetPlaybackScale(hurry * speed);
            _sprite.Play("climb");
            RaiseSelf();
            _tween = CreateTween();
            Over(0.35, f => PlaceClimb(Mathf.Lerp(start, On(low), f), Mathf.Lerp(ground, low, f) - 14 * art * Mathf.Sin(f * Mathf.Pi)));
            Then(() => stalk.Shake(4));
            Over(way / (ClimbRate * art * hurry), f => { var y = Mathf.Lerp(low, high, f); PlaceClimb(On(y), y); });
            Then(() =>
            {
                Climbing = "aloft";
                _sprite.Freeze();
                stalk.Rumble();
                plan.Moment("top");
            });
            for (var i = 0; i < 4; i++)
            {
                Wait(plan.Aloft / 4);
                Then(stalk.Rumble);
            }
            Then(() =>
            {
                Climbing = "slide";
                _sprite.Play("climb_down");
                plan.Moment("down");
                stalk.Shake(6);
            });
            Over(0.35 + way / (560 * art), f => { var y = Mathf.Lerp(high, low, f * f * (1.6f - 0.6f * f)); PlaceClimb(On(y), y); });
            Over(0.3, f => PlaceClimb(Mathf.Lerp(On(low), start, f), Mathf.Lerp(low, ground, f * f) - 10 * art * Mathf.Sin(f * Mathf.Pi)));
            Then(() =>
            {
                PlaceClimb(start, GroundY());
                _sprite.SetClimb(0, null);
                _sprite.SetPlaybackScale(1f);
                SetState(BodyState.Ground);
                _sprite.Play("idle");
                LandSquash(0.9f);
                Climbing = "show";
            });
            Wait(0.45);
            Then(() => Show(plan.Moment("landed")));
        }

        void Show(Texture2D? prize)
        {
            if (prize == null || !_sprite.HasAnimation("present_start") || !_sprite.TryGetHold("present", out var hands)) { plan.Moment("kept"); Finish(); return; }
            _sprite.Play("present_start");
            var half = prize.GetSize() * art / 2f;
            var show = new Vector2(hands.X, hands.Y - half.Y - 4);
            var pocket = new Vector2(wide / 2f - 11 * art, BodySprite.FeetY - 38 * art);
            FindLift = Math.Max(0, Mathf.CeilToInt(BodySprite.FeetY - BodySprite.Headroom - (show.Y - half.Y)) + 8);
            _sprite.SetFindFx(new Color(1f, 0.85f, 0.35f), 3);
            _sprite.ShowFind(prize, show);
            _sprite.FindRegion(show, show);
            plan.Moment("kept");
            _tween = CreateTween();
            Wait(3.2);
            Then(() => { plan.Moment("wither"); _sprite.FindRegion(show, pocket); });
            Over(0.35, f => _sprite.MoveFind(show.Lerp(pocket, f), 1f - 0.7f * f));
            Then(() => { _sprite.HideFind(); FindLift = 0; _sprite.PlayOnce("present_start", true, Finish, speed); });
        }

        void Finish()
        {
            if (!Live()) return;
            stalk.Leave();
            EndScene();
            EndClimb(true);
            UpdateAnimation();
            ScheduleWander();
        }

        void GiveUp()
        {
            if (!Live()) return;
            EndClimb(false);
            UpdateAnimation();
            ScheduleWander();
        }

        if (Math.Abs(_win.Position.X - target) < 8) Arrive(0);
        else
        {
            WalkWithTurn(target > _win.Position.X, _win.Position.X, target, usable.Position.X, usable.End.X - _win.Size.X, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Arrive(20));
        }
        return true;
    }

    /// <summary>Her window at a place on the stalk: over the top of the screen it stays there and she is drawn further up in it.</summary>
    void PlaceClimb(float x, float y)
    {
        if (_climb is not { } plan) return;
        var top = Mathf.RoundToInt(plan.Stalk.CloudLine - 24 * BodySprite.ArtScale);
        var at = new Vector2I(Mathf.RoundToInt(x), Math.Max(top, Mathf.RoundToInt(y)));
        _win.Position = at;
        var over = Climbing is "climb" or "aloft" or "slide" && y < plan.Stalk.CloudFoot;
        _sprite.SetClimb(Math.Max(0, top - Mathf.RoundToInt(y)), over ? plan.Stalk.CloudLine - at.Y : null);
    }

    /// <summary>Part of <see cref="EndPlant"/> and of the scene's cut: whatever ended it, everything is as before.</summary>
    void EndClimb(bool done)
    {
        if (_climb is not { } plan) return;
        (_climb, _planting, _tending) = (null, false, false);
        var on = Climbing is not ("" or "walk");
        Climbing = "";
        _sprite.SetClimb(0, null);
        _sprite.SetPlaybackScale(1f);
        if (!done && on)
        {
            FindLift = 0;
            _sprite.HideFind();
            plan.Stalk.Leave();
        }
        plan.Ended(done);
    }
}
