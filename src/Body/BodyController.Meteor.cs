using System;
using Godot;

namespace Lily.Body;

// A meteor comes down beside her (Brain.Meteor.cs, MeteorSky, MeteorWindow): she sees the light, ducks as it falls, is rocked by the strike,
// goes over, touches it and jumps back because it is hot. Later she fetches what was in it, one thing at a time, over her head. It counts as
// tending a plant (Planting), not as a scene: called away, the meteor waits for her. Cracking it is ChopField (BodyController.Chop.cs).
public partial class BodyController
{
    /// <summary><see cref="X"/>: where it comes down (desktop px). <see cref="Moment"/>: "touch" (ouch), "over" as they come. <see cref="Shy"/>: how near she goes (art px from its middle). <see cref="Far"/>: on another monitor, so she only watches; what she does about it is for the asker.</summary>
    public sealed record WatchPlan(float X, float Shy, Action<string> Moment, Action<bool> Ended, bool Far = false);

    /// <summary><see cref="Next"/> = what to fetch now (null = nothing left); <see cref="Offer"/> = she stands there: it is to come to her (Reach / Caught), false = it cannot.</summary>
    public sealed record HaulPlan(Func<GatherTarget?> Next, Func<bool> Offer, Action<bool> Ended);

    WatchPlan? _watch;
    HaulPlan? _haul;

    /// <summary>What she is doing about a meteor: "look", "duck", "rocked", "near", "back", "fetch"; "" = nothing.</summary>
    public string Meteoring { get; private set; } = "";

    /// <summary>Whoever has asked her to catch things (Reach, Caught).</summary>
    object? CatchOwner => (object?)_lead ?? (object?)_haul ?? _visit;

    /// <summary>She has seen the light: she stands and stares. False if she cannot right now.</summary>
    public bool Watch(WatchPlan plan)
    {
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null) return false;
        StopTween();
        _wander.Stop();
        _planting = true;
        _watch = plan;
        Meteoring = "look";
        var way = plan.X > CentreX ? 1 : -1;
        _tween = CreateTween();
        Over(plan, 0.5, f => _sprite.SetLean(-way * 0.06f * f));         // she leans back to see it
        return true;
    }

    void Over(WatchPlan plan, double seconds, Action<float> step) =>
        _tween!.TweenMethod(Callable.From<float>(f => { if (_watch == plan) step(f); }), 0f, 1f, seconds / Math.Max(0.1f, PlantSpeed));

    void Then(WatchPlan plan, Action act) => _tween!.TweenCallback(Callable.From(() => { if (_watch == plan) act(); }));

    /// <summary>Here it comes: down she goes, away from it.</summary>
    public void MeteorFalls()
    {
        if (_watch is not { Far: false } plan || Meteoring != "look") return;
        Meteoring = "duck";
        var way = plan.X > CentreX ? 1 : -1;
        _tween?.Kill();
        _tween = CreateTween();
        Over(plan, 0.3, f => { _sprite.SetLean(way * Mathf.Lerp(-0.06f, 0.1f, f)); _sprite.SetSquash(1 + 0.07f * f, 1 - 0.16f * f); });
    }

    /// <summary>It has struck: the wind of it, a good look, and over she goes.</summary>
    public void MeteorStruck()
    {
        if (_watch is not { } plan || Meteoring is not ("look" or "duck")) return;
        Meteoring = "rocked";
        var way = plan.X > CentreX ? 1 : -1;
        _tween?.Kill();
        _tween = CreateTween();
        if (plan.Far)                                                                // over there: a start, and she is off
        {
            Over(plan, 0.15, f => _sprite.SetLean(way * Mathf.Lerp(-0.06f, 0.1f, f)));
            Over(plan, 0.4, f => _sprite.SetLean(way * 0.1f * (1 - f)));
            _tween.TweenInterval(0.6 / Math.Max(0.1f, PlantSpeed));
            Then(plan, () => EndWatch(plan));
            return;
        }
        Over(plan, 0.12, f => { _sprite.SetLean(way * Mathf.Lerp(0.1f, 0.24f, f)); _sprite.SetSquash(1 + 0.07f * (1 - f), 1 - 0.16f * (1 - f)); });
        Over(plan, 0.7, f => _sprite.SetLean(way * 0.24f * (1 - f) * Mathf.Cos(f * 9)));
        Then(plan, () => { _sprite.SetLean(0f); _sprite.SetSquash(1f, 1f); });
        _tween.TweenInterval(1.5 / Math.Max(0.1f, PlantSpeed));
        Then(plan, () => GoNear(plan, way));
    }

    void GoNear(WatchPlan plan, int way)
    {
        Meteoring = "near";
        var usable = UsableRect();
        var most = Math.Max(usable.Position.X, usable.End.X - _win.Size.X);
        var target = Math.Clamp((int)(plan.X - way * plan.Shy * BodySprite.ArtScale - _win.Size.X / 2f), usable.Position.X, most);
        if (Math.Abs(target - _win.Position.X) < 8) { Touch(20); return; }
        WalkWithTurn(target > _win.Position.X, _win.Position.X, target, usable.Position.X, most, x =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
        }, () => Touch(20), speed: 1.2f);

        void Touch(int turns)
        {
            if (_watch != plan || State != BodyState.Ground) return;
            _wander.Stop();
            var speed = Math.Max(0.1f, PlantSpeed);
            if (_turning && turns > 0) { GetTree().CreateTimer(0.1).Timeout += () => Touch(turns - 1); return; }
            var from = _win.Position.X;
            var to = Math.Clamp(from - way * (int)(22 * BodySprite.ArtScale), usable.Position.X, most);
            _tween?.Kill();
            _tween = CreateTween();
            _tween.TweenInterval(0.5 / speed);
            Over(plan, 0.35, f => _sprite.SetLean(way * 0.16f * f));                 // nose first
            _tween.TweenInterval(0.15 / speed);
            Then(plan, () => { Meteoring = "back"; plan.Moment("touch"); });
            Over(plan, 0.32, f =>                                                    // and off it in one jump
            {
                _sprite.SetLean(way * 0.16f * (1 - 2.2f * f));
                _win.Position = new Vector2I((int)Mathf.Lerp(from, to, f), GroundY() - (int)(15 * BodySprite.ArtScale * 4 * f * (1 - f)));
            });
            Then(plan, () => LandSquash(0.7f));
            Over(plan, 0.3, f => _sprite.SetLean(-way * 0.19f * (1 - f)));
            _tween.TweenInterval(1.4 / speed);
            Then(plan, () => EndWatch(plan));
        }
    }

    /// <summary>It is not coming after all (it was called off on its way): she stops staring.</summary>
    public void MeteorGone()
    {
        if (_watch is not { } plan || Meteoring is not ("look" or "duck")) return;
        _tween?.Kill();
        _sprite.SetSquash(1f, 1f);
        EndWatch(plan);
    }

    void EndWatch(WatchPlan plan)
    {
        _watch = null;
        Meteoring = "";
        _planting = false;
        _sprite.SetLean(0f);
        UpdateAnimation();
        ScheduleWander();
        plan.Moment("over");
        plan.Ended(true);
    }

    /// <summary>She fetches what lies there: to each thing, up go her arms, it flies into them, she shows it and puts it away. False if she cannot right now.</summary>
    public bool Haul(HaulPlan plan)
    {
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null) return false;
        var usable = UsableRect();
        if (plan.Next() is not { } first || first.X < usable.Position.X || first.X >= usable.End.X) return false;
        StopTween();
        _wander.Stop();
        _planting = true;
        _haul = plan;
        Meteoring = "fetch";
        var speed = Math.Max(0.1f, PlantSpeed);
        bool Live() => _haul == plan && State == BodyState.Ground;
        void Later(double seconds, Action then) => GetTree().CreateTimer(seconds / speed).Timeout += () => { if (Live()) then(); };

        void Go()
        {
            if (!Live()) return;
            if (plan.Next() is not { } thing) { Done(); return; }
            var right = thing.X > CentreX;
            var most = Math.Max(usable.Position.X, usable.End.X - _win.Size.X);
            var target = Math.Clamp((int)(thing.X - _win.Size.X / 2f + (right ? -1 : 1) * 26 * BodySprite.ArtScale), usable.Position.X, most);
            if (Math.Abs(thing.X - CentreX) < 44 * BodySprite.ArtScale || Math.Abs(target - _win.Position.X) < 8) { Offer(thing, 0); return; }
            WalkWithTurn(target > _win.Position.X, _win.Position.X, target, usable.Position.X, most, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Offer(thing, 20), speed: 1.3f);
        }

        void Offer(GatherTarget thing, int turns)
        {
            _wander.Stop();
            if (!Live()) return;
            if (!thing.There()) { Go(); return; }                         // (the user was quicker)
            if ((_turning && turns-- > 0) || !thing.Lies()) { Later(0.1, () => Offer(thing, turns)); return; }
            if (!plan.Offer()) { Later(0.3, Go); return; }
            Wait(0);
        }

        void Wait(int waited)
        {
            if (!Live()) return;
            if (Catching == "reach" && waited > 20) LowerArms();          // (it never came)
            if (Catching.Length > 0) { Later(0.2, () => Wait(Catching == "reach" ? waited + 1 : 0)); return; }
            Later(0.2, Go);
        }

        void Done()
        {
            _haul = null;
            Meteoring = "";
            _planting = false;
            UpdateAnimation();
            ScheduleWander();
            plan.Ended(true);
        }

        Go();
        return true;
    }

    /// <summary>Part of <see cref="EndPlant"/>: whatever cut it short.</summary>
    void EndMeteor()
    {
        if (_watch is { } watch)
        {
            _watch = null;
            Meteoring = "";
            _sprite.SetLean(0f);
            _sprite.SetSquash(1f, 1f);
            watch.Ended(false);
        }
        if (_haul is not { } haul) return;
        _haul = null;
        Meteoring = "";
        if (Catching.Length > 0)
        {
            (Catching, _tending, FindLift) = ("", false, 0);
            _sprite.HideFind();
        }
        haul.Ended(false);
    }
}
