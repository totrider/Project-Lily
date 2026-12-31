using System;
using Godot;

namespace Lily.Body;

// The sleepy poppies get her (Brain.Poppies.cs runs them): she goes to smell them, sways, and lies down for an ordinary nap beside them
// (BodyController.Nap.cs). No scene: picked up asleep she is as grumpy as ever, and the poppies wait.
public partial class BodyController
{
    /// <summary>
    /// <see cref="Foot"/> = the middle of their bottom edge, <see cref="There"/> = they still wait, <see cref="Seconds"/> = how long she sleeps.
    /// <see cref="Moment"/>: "sniff", "sway", "sleep". <see cref="Ended"/>: true = she slept it out and is on her feet, false = cut short.
    /// </summary>
    public sealed record DozePlan(Vector2 Foot, Func<bool> There, double Seconds, Action<string> Moment, Action<bool> Ended);

    DozePlan? _doze;

    /// <summary>What the poppies have her doing: "", "walk", "sniff", "sway" or "sleep" (from lying down to getting up).</summary>
    public string Dozing { get; private set; } = "";

    const float DozeBeside = 66;              // art px from the middle of the poppies to hers

    /// <summary>Off she goes. False if she cannot right now.</summary>
    public bool DozeBy(DozePlan plan)
    {
        var usable = UsableRect();
        var art = BodySprite.ArtScale;
        var wide = BodySprite.WindowSize.X;
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null || !_sprite.HasAnimation("nap")
            || plan.Foot.X < usable.Position.X || plan.Foot.X >= usable.End.X) return false;
        float Beside(int side) => plan.Foot.X + side * DozeBeside * art - wide / 2f;
        var from = CentreX < plan.Foot.X ? -1 : 1;
        if (!RoomToStand(plan.Foot, Beside(from))) from = -from;
        var most = Math.Max(usable.Position.X, usable.End.X - wide);
        var home = Math.Clamp((int)Beside(from), usable.Position.X, most);

        StopTween();
        _wander.Stop();
        _planting = true;
        _doze = plan;
        Dozing = "walk";
        var speed = Math.Max(0.1f, PlantSpeed);
        bool Live() => _doze == plan;

        void Arrive(int waits)
        {
            if (!Live() || State != BodyState.Ground) return;
            _wander.Stop();
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => Arrive(waits - 1); return; }
            if (!plan.There()) { GiveUp(); return; }
            _win.Position = new Vector2I(home, GroundY());
            _tending = true;                                              // (UpdateAnimation leaves her poses alone from here)
            _sprite.Play("idle");
            Dozing = "sniff";
            plan.Moment("sniff");
            _tween = CreateTween();
            _tween.TweenInterval(2.2 / speed);
            _tween.TweenCallback(Callable.From(() => { if (Live()) { Dozing = "sway"; plan.Moment("sway"); } }));
            const float sway = 3.2f;
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (Live()) _sprite.SetLean(0.16f * Mathf.Sin(f * sway * 2.2f) * f);
            }), 0f, 1f, sway / speed);
            _tween.TweenCallback(Callable.From(LieDown));
        }

        void LieDown()
        {
            if (!Live()) return;
            _sprite.SetLean(0f);
            (_planting, _tending) = (false, false);                       // (from here it is a nap like any other)
            if (!plan.There() || !Nap(plan.Seconds / speed)) { GiveUp(); return; }
            Dozing = "sleep";
            plan.Moment("sleep");
        }

        void GiveUp()
        {
            StopTween();
            EndDoze(false);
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

    /// <summary>Slept out (from <see cref="WakeUp"/>), or whatever cut it short (EndPlant while she is on her feet, CutNap once she lies).</summary>
    void EndDoze(bool done)
    {
        if (_doze is not { } plan) return;
        if (Dozing == "sway") _sprite.SetLean(0f);
        _doze = null;
        if (Dozing != "sleep") (_planting, _tending) = (false, false);
        Dozing = "";
        plan.Ended(done);
    }
}
