using System;
using Godot;

namespace Lily.Body;

// Leading the rootlings (Brain.Rootlings.cs, CrewWindow): she whistles, walks a stretch with all of them behind her, comes back part of the
// way, sends them off and waits for them. It counts as tending a plant (Planting), not as a scene: called away, they manage without her.
public partial class BodyController
{
    /// <summary><see cref="Moment"/>: "whistle", "march", "send" as they come; <see cref="Home"/>: is everything there?</summary>
    public sealed record LeadPlan(Action<string> Moment, Func<bool> Home, Action<bool> Ended);

    LeadPlan? _lead;

    /// <summary>"whistle", "march", "wait"; "" = she is not leading anybody.</summary>
    public string Leading { get; private set; } = "";

    /// <summary>Off she goes. False if she cannot right now.</summary>
    public bool Lead(LeadPlan plan)
    {
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null) return false;
        var usable = UsableRect();
        StopTween();
        _wander.Stop();
        _planting = true;
        _lead = plan;
        var speed = Math.Max(0.1f, PlantSpeed);
        var waited = 0;
        bool Live() => _lead == plan && State == BodyState.Ground;
        void Later(double seconds, Action then) => GetTree().CreateTimer(seconds / speed).Timeout += () => { if (Live()) then(); };

        void March(float way, Action then)
        {
            var most = Math.Max(usable.Position.X, usable.End.X - _win.Size.X);
            var target = Math.Clamp((int)(_win.Position.X + way), usable.Position.X, most);
            if (Math.Abs(target - _win.Position.X) < 20 * BodySprite.ArtScale) { then(); return; }
            WalkWithTurn(target > _win.Position.X, _win.Position.X, target, usable.Position.X, most, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => { _wander.Stop(); Later(0.7, then); }, speed: 1.2f);
        }

        void Wait()
        {
            _wander.Stop();
            if (!plan.Home() && ++waited < 300) { Later(0.2, Wait); return; }      // (a minute at most: they find her anyway)
            Leading = "";
            _lead = null;
            _planting = false;
            UpdateAnimation();
            ScheduleWander();
            plan.Ended(true);
        }

        Leading = "whistle";
        plan.Moment("whistle");
        LandSquash(0.4f);
        Later(1.7, () =>
        {
            Leading = "march";
            plan.Moment("march");
            var way = CentreX < usable.Position.X + usable.Size.X / 2f ? 1 : -1;       // where there is more room
            var far = (float)GD.RandRange(95.0, 150.0) * BodySprite.ArtScale;
            March(way * far, () => March(-way * far * 0.6f, () =>
            {
                Leading = "wait";
                plan.Moment("send");
                LandSquash(0.5f);
                Wait();
            }));
        });
        return true;
    }

    void EndLead()
    {
        if (_lead is not { } plan) return;
        _lead = null;
        Leading = "";
        plan.Ended(false);
    }
}
