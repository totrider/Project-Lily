using System;
using Godot;

namespace Lily.Body;

// Swallowed by the cow plant and spat out again (Brain.CowPlant.cs runs it, CowPlant.cs is the plant). She walks up to the cake it
// holds out and reaches for it: so far she can be picked up as ever. From the moment the jaws come for her it is a scene, until
// she flies out again. She goes in with the machinery of the tumble: her whole figure turned, shrunk and moved, whatever she wears.
public partial class BodyController
{
    /// <summary>
    /// <see cref="Cake"/> = where her hand goes (desktop px); <see cref="FromLeft"/> = she comes to it from the left; <see cref="There"/> =
    /// the cake is still held out; <see cref="Reached"/> = her fingers are nearly on it; <see cref="Lunge"/> = it comes for her: returns the place her
    /// middle ends up in; <see cref="Gulped"/> = she is in; <see cref="Tug"/> = the user takes hold of her; <see cref="Ended"/>(false) = cut short.
    /// </summary>
    public sealed record SwallowPlan(Vector2 Cake, bool FromLeft, Func<bool> There, Action Reached, Func<Vector2> Lunge, Action Gulped, Action Tug, double Longest, Action<bool> Ended);

    SwallowPlan? _swallow;

    /// <summary>She is inside.</summary>
    public bool Swallowed { get; private set; }

    /// <summary>How far to the side of the cake her window reaches (px): that much room it needs beside it.</summary>
    public static int CakeRoom => BodySprite.WindowSize.X;

    /// <summary>Is there room for her window at <paramref name="x"/> .. + its width, on the screen a plant at <paramref name="foot"/> stands on?</summary>
    public bool RoomToStand(Vector2 foot, float x)
    {
        foreach (var raw in _screensRaw())
            if (foot.X >= raw.Position.X && foot.X < raw.End.X) return x >= raw.Position.X && x + BodySprite.WindowSize.X <= raw.End.X;
        return false;
    }

    /// <summary>She goes for the cake. False if she cannot right now.</summary>
    public bool TakeCake(SwallowPlan plan)
    {
        var usable = UsableRect();
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null
            || _sprite.Swinger is not { Loaded: true } swinger || !_sprite.HasAnimation("swingbody_side") || !_sprite.HasAnimation("fall")
            || plan.Cake.X < usable.Position.X || plan.Cake.X >= usable.End.X) return false;
        var right = plan.FromLeft;
        var wide = BodySprite.WindowSize.X;
        var reach = new Vector2(-17, -3);                                         // her arm held out, from her near shoulder
        var hand = BodySprite.FrameToWindow(swinger.Shoulder(0) + reach).X;
        var target = Math.Clamp((int)(plan.Cake.X - (right ? wide - hand : hand)), usable.Position.X, Math.Max(usable.Position.X, usable.End.X - wide));

        StopTween();
        _wander.Stop();
        _planting = true;
        _swallow = plan;
        var speed = Math.Max(0.1f, PlantSpeed);
        bool Live() => _swallow == plan;

        SwingRig.Pose Arm(Vector2 from) => new(0, swinger.Shoulder(0) + from, 0f, -5f);

        void Arrive(int waits)
        {
            if (!Live() || State != BodyState.Ground) return;
            _wander.Stop();
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => Arrive(waits - 1); return; }
            _win.Position = new Vector2I(target, _win.Position.Y);
            Turn(right, false, Reach);
        }

        void Reach()
        {
            if (!Live()) return;
            if (!plan.There()) { GiveUp(); return; }
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(SwingBody(right));
            swinger.HoldNothing();
            _sprite.ShowSwing(Arm(ArmDown));
            _tween = CreateTween();
            _tween.TweenInterval(0.35 / speed);
            _tween.TweenMethod(Callable.From<float>(f => { if (Live()) _sprite.ShowSwing(Arm(ArmDown.Lerp(reach, f))); }), 0f, 1f, 0.6 / speed);
            _tween.TweenCallback(Callable.From(() => { if (Live()) plan.Reached(); }));
            _tween.TweenInterval(0.5 / speed);                                    // the cake is gone, her hand is still out
            _tween.TweenCallback(Callable.From(GoIn));
        }

        void GoIn()
        {
            if (!Live()) return;
            if (!plan.There() || !BeginScene(new Scene("swallowed", plan.Longest, down => { if (down) plan.Tug(); }, () => EndSwallow(false)))) { GiveUp(); return; }
            var from = BodyCentre();
            var into = plan.Lunge();
            Perch = Lily.Platform.WindowId.None;
            (_tPos, _tAngle, _tScale, _tGlow) = (from, 0, 1, 0);
            _swingStarted = false;
            _sprite.SetSwing(0);
            SetState(BodyState.Falling);
            PlaceTumble();
            var turn = (right ? 1 : -1) * 1.75f;                                   // head first
            _tween = CreateTween();
            _tween.TweenInterval(0.1 / speed);
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                var g = f * f;
                _tPos = from.Lerp(into, g) - new Vector2(0, 46 * BodySprite.ArtScale * Mathf.Sin(f * Mathf.Pi) * (1 - f));
                _tAngle = turn * Mathf.Sin(f * Mathf.Pi / 2);
                _tScale = 1 - 0.7f * g * g;
                PlaceTumble();
            }), 0f, 1f, 0.32 / speed);
            _tween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                _tScale = 0.05f;                                                   // (behind its cheeks; her window has nothing to show)
                PlaceTumble();
                Swallowed = true;
                plan.Gulped();
            }));
        }

        void GiveUp()
        {
            if (!Live()) return;
            EndSwallow(false);
            UpdateAnimation();
            ScheduleWander();
        }

        if (Math.Abs(_win.Position.X - target) < 8) Arrive(0);
        else
        {
            WalkWithTurn(target > _win.Position.X, _win.Position.X, target, usable.Position.X, usable.End.X - _win.Size.X, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Arrive(20), speed: 1.4f);                                     // (it is cake)
        }
        return true;
    }

    /// <summary>Out she comes, at <paramref name="from"/>, flying. False if she is not in there.</summary>
    public bool SpitOut(Vector2 from, Vector2 velocity)
    {
        if (!Swallowed || _swallow is not { } plan) return false;
        (Swallowed, _swallow, _planting) = (false, null, false);
        EndScene();
        if (!BeginTumble(TumbleMode.Spit, from, velocity, Math.Sign(velocity.X) * 7f, _tAngle, 0.3f, 0f)) { StopTween(); Fall(); }
        plan.Ended(true);
        return true;
    }

    void EndSwallow(bool done)
    {
        if (_swallow is not { } plan) return;
        (Swallowed, _swallow, _planting) = (false, null, false);
        plan.Ended(done);
    }

    /// <summary>Puts her own window above all others again.</summary>
    public void RaiseSelf() => _sensor.RaiseOverlay(OverlayHandle());
}
