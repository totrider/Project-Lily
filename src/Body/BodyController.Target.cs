using System;
using Godot;
using Lily.Platform;

namespace Lily.Body;

// Target practice: on the ground she walks a little way off, sets up her target (TargetWindow.cs), walks back, shoots at it with the
// ordinary bow routine (Shoot), walks over again and packs it up. Where each arrow goes and what it earns is the caller's
// (Brain.Target.cs): this file is the moves. Every interruption ends it at once through StopTween.
public partial class BodyController
{
    /// <summary>
    /// One go at the target. <see cref="Fire"/> is called as she lets an arrow go; <see cref="Again"/> is asked after each arrow;
    /// <see cref="Ready"/> when she is about to take out the bow. <see cref="Ended"/> when she has packed up (true) or was cut short (false).
    /// </summary>
    public sealed record TargetPlan(int Distance, Action Fire, Func<bool> Again, Action? Ready = null, Action? Shot = null, Action<bool>? Ended = null);

    bool _targeting;
    TargetPlan? _targetPlan;
    double _lastTarget = -1e9;

    /// <summary>True from the walk to set the target up until it is packed away.</summary>
    public bool AtTarget => _targeting;
    public TargetWindow? Target { get; private set; }
    public double TargetChance { get; set; } = 0.04;
    public double TargetCooldown { get; set; } = 600;
    public Func<bool>? TargetOnWander { get; set; }

    const float TargetWalk = 1.8f;                                               // how briskly she goes to and fro

    public void UseTarget(TargetWindow target)
    {
        Target = target;
        target.Revealed += () => _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, target.GetWindowId()));
    }

    bool TargetOnPause() => TargetOnWander != null && State == BodyState.Ground && Time.GetTicksMsec() / 1000.0 - _lastTarget >= TargetCooldown
        && GD.Randf() < TargetChance && TargetOnWander();

    /// <summary>She practises from where she stands (on the ground only). False if she cannot now, or there is no room for the target
    /// on either side (it keeps off the middle of the front window, where the text fields are).</summary>
    public bool PractiseShooting(TargetPlan plan)
    {
        if (!IdleOnGround || _walking || _turning || _sit != null || Target is not { } target || FullscreenInFront()
            || _sprite.Rig is not { Loaded: true } || !_sprite.HasAnimation("shootbody_side")) return false;
        var room = UsableRect();
        var half = TargetWindow.HalfWidth;
        bool Fits(bool right)
        {
            var x = CentreX + (right ? plan.Distance : -plan.Distance);
            return x - half >= room.Position.X && x + half <= room.End.X && !(KeepClearSpan() is { } span && x + half > span.From && x - half < span.To);
        }
        var (leftOk, rightOk) = (Fits(false), Fits(true));
        if (!leftOk && !rightOk) return false;
        var right = leftOk && rightOk ? GD.Randf() < 0.5f : rightOk;

        StopTween();
        _wander.Stop();
        _targeting = true;
        _targetPlan = plan;
        _lastTarget = Time.GetTicksMsec() / 1000.0;
        var home = _win.Position.X;
        var foot = new Vector2(CentreX + (right ? plan.Distance : -plan.Distance), _win.Position.Y + BodySprite.FeetY);
        var beside = (int)foot.X - (right ? 1 : -1) * (int)(half + 34f * BodySprite.ArtScale) - _win.Size.X / 2;
        bool Live() => _targeting && _targetPlan == plan;

        void WalkTo(int x, Action then) => WalkWithTurn(x > _win.Position.X, _win.Position.X, x, room.Position.X, room.End.X - _win.Size.X, at =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(at, _win.Position.Y);
        }, () => { if (Live()) { _wander.Stop(); then(); } }, speed: TargetWalk);
        void Pause(double seconds, Action then)
        {
            _tween?.Kill();
            _tween = CreateTween();
            _tween.TweenInterval(seconds);
            _tween.TweenCallback(Callable.From(() => { if (Live()) then(); }));
        }
        void Finish(bool done)
        {
            _targeting = false;
            _targetPlan = null;
            UpdateAnimation();
            ScheduleWander();
            plan.Ended?.Invoke(done);
        }
        void Collect() => Pause(0.35, () =>
        {
            LandSquash(0.6f);
            target.Pack();
            Pause(0.6, () => Finish(true));
        });
        void Loose()
        {
            plan.Ready?.Invoke();
            // (Shoot starts from a clean slate, StopTween: that must not count as an interruption of the practice)
            _targeting = false;
            var ok = Shoot(() => target.Bull, plan.Fire, () =>
            {
                if (!Live()) return;
                _wander.Stop();
                plan.Shot?.Invoke();
                Pause(0.3, () => WalkTo(beside, Collect));
            }, plan.Again);
            _targeting = true;
            if (ok) return;
            target.Pack();
            Finish(false);
        }
        WalkTo(beside, () => Pause(0.3, () =>
        {
            if (!target.Place(foot, !right)) { Finish(false); return; }
            LandSquash(0.6f);
            Pause(0.8, () => WalkTo(home, () => Pause(0.35, Loose)));
        }));
        return true;
    }

    /// <summary>Stops the practice where it is (something came up that she must not be in the way of).</summary>
    public void StopPractice()
    {
        if (_targeting) AbortWalk();
    }

    void EndTarget()
    {
        if (!_targeting) return;
        _targeting = false;
        var plan = _targetPlan;
        _targetPlan = null;
        Target?.Pack();
        plan?.Ended?.Invoke(false);
    }

    public string DebugTarget(TargetPlan plan)
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Ground) { Fall(); return "she is on a window: she climbs down first, press again"; }
        return PractiseShooting(plan) ? "off to set up her target" : "she cannot practise here: no room for the target on either side (it keeps off the middle of the front window), or something is full screen";
    }
}
