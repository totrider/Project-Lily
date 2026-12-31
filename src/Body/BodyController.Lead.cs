using System;
using Godot;

namespace Lily.Body;

// Leading the rootlings (Brain.Rootlings.cs, CrewWindow): she whistles, walks a stretch with all of them behind her, comes back part of the
// way, sends them off, waits for them and catches what they toss her: a find over her head, to be looked at, a coin straight into her pouch. It counts as tending a plant (Planting), not as a scene: called away, they manage without her.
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
        var (waited, reached) = (0, 0);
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
            if (Catching == "reach" && ++reached > 12) LowerArms();                  // (it never came)
            else if (Catching != "reach") reached = 0;
            if (Catching.Length > 0 || (!plan.Home() && ++waited < 400)) { Later(0.2, Wait); return; }      // (a minute at most: they find her anyway)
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

    /// <summary>What she does about a thing that is tossed to her: "reach" (it is in the air), "show" (over her head), "lower"; "" = nothing.</summary>
    public string Catching { get; private set; } = "";

    /// <summary>Is she there to catch something? 0 = no, 1 = in a moment, 2 = yes.</summary>
    public int ReadyToCatch => _lead == null || Leading != "wait" || State != BodyState.Ground ? 0 : Catching.Length > 0 || _turning ? 1 : 2;

    Vector2 PouchAt => new(BodySprite.WindowSize.X / 2f - 11 * BodySprite.ArtScale, BodySprite.FeetY - 38 * BodySprite.ArtScale);

    Vector2 OverHead(Texture2D thing)
    {
        if (!_sprite.TryGetHold("present", out var hands)) hands = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - BodySprite.Headroom);
        return hands - new Vector2(0, thing.GetHeight() * BodySprite.ArtScale / 2f + 4);
    }

    /// <summary>Here it comes. A find: up go her arms; null: a coin, for her pouch. Where it is to fly to (desktop px).</summary>
    public Func<Vector2> Reach(Texture2D? find)
    {
        Catching = "reach";
        if (find == null) return () => _win.Position + PouchAt;
        _tending = true;                          // (UpdateAnimation leaves her poses alone from here)
        _sprite.Play(_sprite.HasAnimation("present_start") ? "present_start" : "idle");
        var at = OverHead(find);
        return () => _win.Position + at;
    }

    /// <summary>The coin is in her pouch.</summary>
    public void CaughtCoin()
    {
        if (Catching != "reach") return;
        Catching = "";
        LandSquash(0.3f);
    }

    /// <summary>She has it, holds it up for as long as <paramref name="caught"/> says (seconds) and puts it into her pouch.</summary>
    public void Caught(Texture2D find, Color glow, int level, Func<double> caught)
    {
        if (CatchOwner is not { } plan || Catching != "reach") return;
        Catching = "show";
        var speed = Math.Max(0.1f, PlantSpeed);
        bool Live() => CatchOwner == plan && Catching is "show" or "lower";
        var show = OverHead(find);
        FindLift = Math.Max(0, Mathf.CeilToInt(BodySprite.FeetY - BodySprite.Headroom - (show.Y - find.GetHeight() * BodySprite.ArtScale / 2f)) + 8);
        _sprite.SetFindFx(glow, level);
        _sprite.ShowFind(find, show);
        _sprite.FindRegion(show, show);
        _tween = CreateTween();
        _tween.TweenInterval(caught() / speed);
        _tween.TweenCallback(Callable.From(() => { if (Live()) _sprite.FindRegion(show, PouchAt); }));
        _tween.TweenMethod(Callable.From<float>(f => { if (Live()) _sprite.MoveFind(show.Lerp(PouchAt, f), 1f - 0.7f * f); }), 0f, 1f, 0.35 / speed);
        _tween.TweenCallback(Callable.From(() => { if (Live()) LowerArms(); }));
    }

    void LowerArms()
    {
        _sprite.HideFind();
        FindLift = 0;
        var plan = CatchOwner;
        Catching = "lower";
        void Down()
        {
            if (CatchOwner != plan || Catching != "lower") return;
            (Catching, _tending) = ("", false);
            _sprite.Play("idle");
        }
        if (_tending && _sprite.HasAnimation("present_start")) _sprite.PlayOnce("present_start", true, Down, Math.Max(0.1f, PlantSpeed)); else Down();
    }

    void EndLead()
    {
        if (_lead is not { } plan) return;
        _lead = null;
        if (Catching.Length > 0)
        {
            (Catching, _tending, FindLift) = ("", false, 0);
            _sprite.HideFind();
        }
        Leading = "";
        plan.Ended(false);
    }
}
