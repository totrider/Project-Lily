using System;
using Godot;

namespace Lily.Body;

// Blowing a dandelion bare (Brain.Dandelion.cs): she stands beside it, draws a deep breath, leans in and blows, as often as it takes.
// It counts as tending a plant (Planting), not as a scene: interrupted, the seeds she has not blown off yet stay on, and she comes back.
public partial class BodyController
{
    const float BlowBeside = 36;                  // her middle from the stalk, art px
    const float MouthHigh = 72;                   // her mouth above the ground as she leans in, art px

    /// <summary><see cref="There"/> = can it still be blown at; <see cref="Puff"/> = a breath leaves her mouth (desktop px), toward the
    /// right (1) or the left (-1); <see cref="Moment"/> "ready", "breath", "watch".</summary>
    public sealed record BlowPlan(Vector2 Foot, Func<bool> There, Action<Vector2, int> Puff, Action<string> Moment, Action<bool> Ended);

    BlowPlan? _blow;

    /// <summary>"walk", "breath", "blow", "watch"; "" = she is not at it.</summary>
    public string Blowing { get; private set; } = "";

    /// <summary>Off she goes. False if she cannot right now, or it is not on her screen.</summary>
    public bool BlowAt(BlowPlan plan)
    {
        var usable = UsableRect();
        var art = BodySprite.ArtScale;
        var wide = BodySprite.WindowSize.X;
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null
            || plan.Foot.X < usable.Position.X || plan.Foot.X >= usable.End.X) return false;
        float Beside(int side) => plan.Foot.X + side * BlowBeside * art - wide / 2f;
        // on the side away from the pointer, so that the wind blows its way
        var from = Pointer().X > plan.Foot.X ? -1 : 1;
        if (!RoomToStand(plan.Foot, Beside(from))) from = -from;
        var most = Math.Max(usable.Position.X, usable.End.X - wide);
        var home = Math.Clamp((int)Beside(from), usable.Position.X, most);

        StopTween();
        _wander.Stop();
        _planting = true;
        _blow = plan;
        Blowing = "walk";
        var speed = Math.Max(0.1f, PlantSpeed);
        bool Live() => _blow == plan;
        void Over(double seconds, Action<float> what) => _tween!.TweenMethod(Callable.From<float>(f => { if (Live()) what(f); }), 0f, 1f, seconds / speed);
        void Then(Action what) => _tween!.TweenCallback(Callable.From(() => { if (Live()) what(); }));
        void Pose(float lean, float swell)        // lean: toward the flower; swell: a chest full of air, or empty
        {
            _sprite.SetLean(from * lean);         // (a positive lean takes her head to the left)
            _sprite.SetSquash(1f + 0.05f * swell, 1f + 0.06f * swell);
        }

        void Arrive(int waits)
        {
            if (!Live() || State != BodyState.Ground) return;
            _wander.Stop();
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => Arrive(waits - 1); return; }
            if (!plan.There()) { Finish(false); return; }
            _win.Position = new Vector2I(home, GroundY());
            _tending = true;                      // (UpdateAnimation leaves her poses alone from here)
            _sprite.Play("idle");
            plan.Moment("ready");
            Breathe(1.0);
        }

        void Breathe(double first)
        {
            if (!Live()) return;
            if (!plan.There()) { Watch(); return; }
            _tween = CreateTween();
            _tween.TweenInterval(first / speed);
            Then(() => { Blowing = "breath"; plan.Moment("breath"); });
            Over(1.1, f => Pose(-0.09f * f, Mathf.SmoothStep(0f, 1f, f)));
            _tween.TweenInterval(0.25 / speed);
            Over(0.12, f => Pose(Mathf.Lerp(-0.09f, 0.17f, f), 1f - 0.4f * f));
            Then(() =>
            {
                Blowing = "blow";
                plan.Moment("blow");
                plan.Puff(new Vector2(CentreX - from * 13 * art, plan.Foot.Y - MouthHigh * art), -from);
            });
            Over(0.85, f => Pose(0.17f, Mathf.Lerp(0.6f, -0.6f, f)));
            Over(0.35, f => Pose(0.17f * (1 - f), -0.6f * (1 - f)));
            Then(() => Breathe(0.7));
        }

        void Watch()
        {
            Blowing = "watch";
            plan.Moment("watch");
            _tween = CreateTween();
            _tween.TweenInterval(2.6 / speed);
            Then(() => Finish(true));
        }

        void Finish(bool done)
        {
            EndBlow(done);
            UpdateAnimation();
            ScheduleWander();
        }

        if (Math.Abs(_win.Position.X - home) < 8) Arrive(0);
        else
            WalkWithTurn(home > _win.Position.X, _win.Position.X, home, usable.Position.X, most, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Arrive(20));
        return true;
    }

    void EndBlow(bool done)
    {
        if (_blow is not { } plan) return;
        if (Blowing != "walk") { _sprite.SetLean(0f); _sprite.SetSquash(1f, 1f); }
        _blow = null;
        Blowing = "";
        (_planting, _tending) = (false, false);
        plan.Ended(done);
    }
}
