using System;
using Godot;

namespace Lily.Body;

// Dumpster diving: a bin lands behind her, she turns her back (a snap, no turn frames), hops in head first, rummages with
// legs and tail in the air, and comes up again. The bin is drawn into the frames (Art/Pipeline/lily_dive.py), so it needs no
// window. What she comes up with is the caller's; this file is the moves. Every interruption ends it through StopTween.
public partial class BodyController
{
    /// <summary>One dive: how long she rummages (seconds); <see cref="Dived"/> when she is head first in the bin,
    /// <see cref="Surfaced"/> when her head comes up, <see cref="Ended"/> when it is over (true) or was cut short (false).</summary>
    /// With a <see cref="Prize"/> she then holds it up for <see cref="HoldSeconds"/> (<see cref="Held"/> is given where its bottom
    /// edge is, window px) and tucks it away, unless it is taken from her first (<see cref="PrizeGone"/>).
    public sealed record DivePlan(double RummageSeconds, double LookSeconds, Action? Dived = null, Action? Surfaced = null, Action<bool>? Ended = null,
        Texture2D? Prize = null, double HoldSeconds = 0, Action<Vector2>? Held = null);

    bool _diving;
    const string DiveSceneName = "dive";
    DivePlan? _dive;

    /// <summary>True from the moment the bin lands until it is gone again.</summary>
    public bool Diving => _diving;
    /// <summary>Playback speed of the whole dive (1 = as designed; the self-test speeds it up).</summary>
    public float DiveSpeed { get; set; } = 1f;

    double _lastDive = -1e9;

    /// <summary>Chance that a pause on the ground becomes a dive, and the least time between two (seconds).</summary>
    public double DiveChance { get; set; } = 0.03;
    public double DiveCooldown { get; set; } = 900;
    /// <summary>Asked when the dice say "dive": the Brain picks what is in the bin and calls <see cref="Dive"/>; true if she started.</summary>
    public Func<bool>? DiveOnWander { get; set; }
    bool DiveDue => DiveOnWander != null && Time.GetTicksMsec() / 1000.0 - _lastDive >= DiveCooldown;

    /// <summary>Her window's place on the desktop (for things drawn beside her).</summary>
    public Vector2I WindowPosition => _win.Position;

    /// <summary>She dives where she stands (on the ground only). False if she cannot right now or has no art for it.</summary>
    public bool Dive(DivePlan plan)
    {
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null
            || !_sprite.HasAnimation("dive_bin") || !_sprite.HasAnimation("dive_climb")
            || !_sprite.HasAnimation("dive") || !_sprite.HasAnimation("dive_up")) return false;
        StopTween();
        _wander.Stop();
        _diving = true;
        _dive = plan;
        _lastDive = Time.GetTicksMsec() / 1000.0;
        var speed = Math.Max(0.1f, DiveSpeed);
        bool Live() => _diving && _dive == plan;

        void Up()
        {
            if (!Live()) return;
            _sprite.PlayOnce("dive_up", false, () =>
            {
                if (!Live()) return;
                _tween = CreateTween();
                _tween.TweenInterval(plan.LookSeconds / speed);
                _tween.TweenCallback(Callable.From(() => HoldUp(plan)));
            }, speed);
            plan.Surfaced?.Invoke();
        }

        void Rummage()
        {
            if (!Live()) return;
            _sprite.Play("dive");
            plan.Dived?.Invoke();
            _tween = CreateTween();
            _tween.TweenInterval(plan.RummageSeconds / speed);
            _tween.TweenCallback(Callable.From(Up));
        }

        _sprite.PlayOnce("dive_bin", false, () =>
        {
            if (!Live()) return;
            BeginScene(new Scene(DiveSceneName, (plan.RummageSeconds + plan.LookSeconds + plan.HoldSeconds) / speed + 30));      // head first in a bin: nobody pulls her out
            _sprite.PlayOnce("dive_climb", false, Rummage, speed);
        }, speed);
        return true;
    }

    /// <summary>Out of the bin with something: she holds it over her head, then tucks it into her pouch.</summary>
    void HoldUp(DivePlan plan)
    {
        if (!_diving || _dive != plan) return;
        if (plan.Prize == null || !_sprite.HasAnimation("present_start") || !_sprite.TryGetHold("present", out var hands)) { FinishDive(plan); return; }
        var speed = Math.Max(0.1f, DiveSpeed);
        _sprite.Play("present_start");                                     // (runs on into the "present" loop by itself)
        var half = plan.Prize.GetSize() * BodySprite.ArtScale / 2f;
        var show = new Vector2(hands.X, hands.Y - half.Y - 4);
        var pocket = new Vector2(BodySprite.WindowSize.X / 2f - 22f * K, BodySprite.FeetY - 76f * K);
        FindLift = Math.Max(0, Mathf.CeilToInt(BodySprite.FeetY - BodySprite.Headroom - (show.Y - half.Y)) + 8);
        _sprite.SetFindFx(Colors.White, 0);
        _sprite.ShowFind(plan.Prize, show);
        _sprite.FindRegion(show, show);
        plan.Held?.Invoke(new Vector2(show.X, show.Y + half.Y));
        _tween = CreateTween();
        _tween.TweenInterval(Math.Max(0.1, plan.HoldSeconds) / speed);
        _tween.TweenCallback(Callable.From(() => _sprite.FindRegion(show, pocket)));
        _tween.TweenMethod(Callable.From<float>(f => _sprite.MoveFind(show.Lerp(pocket, f), 1f - 0.7f * f)), 0f, 1f, 0.3 / speed);
        _tween.TweenCallback(Callable.From(() => FinishDive(plan)));
    }

    /// <summary>What she was holding up is gone (the gull has it): her hands are empty and the dive is over.</summary>
    public void PrizeGone()
    {
        if (!_diving || _dive is not { } plan) return;
        _tween?.Kill();
        _sprite.HideFind();
        _tween = CreateTween();
        _tween.TweenInterval(0.8 / Math.Max(0.1f, DiveSpeed));            // she stares after it
        _tween.TweenCallback(Callable.From(() => FinishDive(plan)));
    }

    /// <summary>Debug: she dives now.</summary>
    public string DebugDive(DivePlan plan)
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Ground) { Fall(); return "she is on a window: she climbs down first, press again"; }
        return Dive(plan) ? "a dumpster! in she goes" : "she cannot dive right now (or the art is missing)";
    }

    void FinishDive(DivePlan plan)
    {
        if (!_diving || _dive != plan) return;
        _diving = false;
        _dive = null;
        FindLift = 0;
        if (SceneName == DiveSceneName) EndScene();
        _sprite.HideFind();
        UpdateAnimation();
        LandSquash(0.6f);
        ScheduleWander();
        plan.Ended?.Invoke(true);
    }

    void EndDive()
    {
        if (!_diving) return;
        _diving = false;
        var plan = _dive;
        _dive = null;
        FindLift = 0;
        _sprite.HideFind();
        plan?.Ended?.Invoke(false);
    }
}
