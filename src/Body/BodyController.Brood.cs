using System;
using Godot;

namespace Lily.Body;

// The dinosaur's egg (Brain.Dino.cs): she goes up to it, hops onto it and sits there to keep it warm; when it stirs under her she hops down,
// stands before it and watches it hatch. It counts as tending a plant (Planting), not as a scene: picked up, the egg waits for her.
public partial class BodyController
{
    const float BroodBeside = 42, BroodWatch = 72, BroodHigh = 35;       // where she hops up from, where she watches from, how high she sits (art px)

    /// <summary><see cref="Side"/>: which side of it she comes from and goes back to (-1 = left). <see cref="On"/>: she sits on it. The rest in art px: where she
    /// hops up from, how high she sits and how far beside its middle (the car of the space junk).</summary>
    public sealed record BroodPlan(Vector2 Foot, int Side, Func<bool> There, Action On, Action<bool> Ended, float Beside = BroodBeside, float High = BroodHigh, float Off = 0);

    BroodPlan? _brood;

    /// <summary>"walk", "up", "sit", "down", "watch"; "" = she is not at an egg.</summary>
    public string Brooding { get; private set; } = "";

    int BroodX(BroodPlan plan, float beside)
    {
        var usable = UsableRect();
        return Math.Clamp((int)(plan.Foot.X + plan.Side * beside * BodySprite.ArtScale - _win.Size.X / 2f), usable.Position.X, Math.Max(usable.Position.X, usable.End.X - _win.Size.X));
    }

    /// <summary>Off she goes to sit on it. False if she cannot right now, or it is not on her screen.</summary>
    public bool Brood(BroodPlan plan)
    {
        var usable = UsableRect();
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null
            || plan.Foot.X < usable.Position.X || plan.Foot.X >= usable.End.X) return false;
        var home = BroodX(plan, plan.Beside);
        StopTween();
        _wander.Stop();
        _planting = true;
        _brood = plan;
        Brooding = "walk";

        void Arrive(int waits)
        {
            if (_brood != plan || State != BodyState.Ground) return;
            _wander.Stop();
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => Arrive(waits - 1); return; }
            if (!plan.There()) { BroodOver(); return; }                    // (it hatched before she got there)
            _tending = true;                                               // (UpdateAnimation leaves her poses alone from here)
            BroodHop(plan, "up", (int)(plan.Foot.X + plan.Off * BodySprite.ArtScale - _win.Size.X / 2f), 0, plan.High, 14, () =>
            {
                Brooding = "sit";
                _sprite.Play("sitB");
                plan.On();
            });
        }

        if (Math.Abs(_win.Position.X - home) < 8) Arrive(0);
        else
            WalkWithTurn(home > _win.Position.X, _win.Position.X, home, usable.Position.X, usable.End.X - _win.Size.X, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Arrive(20));
        return true;
    }

    /// <summary>Onto it or off it: the sitting down (or getting up) and the arc at once.</summary>
    void BroodHop(BroodPlan plan, string how, int toX, float fromUp, float toUp, float arc, Action landed)
    {
        Brooding = how;
        var speed = Math.Max(0.1f, PlantSpeed);
        var from = _win.Position.X;
        _sprite.PlayOnce("sitB_down", how == "down", () => { }, speed);
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f =>
        {
            if (_brood != plan || Brooding != how) return;
            var t = Math.Clamp((f - 0.12f) / 0.8f, 0, 1);
            var up = Mathf.Lerp(fromUp, toUp, t) + arc * 4 * t * (1 - t);
            _win.Position = new Vector2I((int)Mathf.Lerp(from, toX, t), GroundY() - (int)(up * BodySprite.ArtScale));
        }), 0f, 1f, _sprite.AnimationSeconds("sitB_down") / speed + 0.02);
        _tween.TweenCallback(Callable.From(() => { if (_brood == plan && Brooding == how) landed(); }));
    }

    /// <summary>The egg moves under her: so far off the ground it is just now (art px).</summary>
    public void BroodLift(float up)
    {
        if (_brood is not { } plan || Brooding != "sit") return;
        var y = GroundY() - (int)((plan.High + up) * BodySprite.ArtScale);
        if (y != _win.Position.Y) _win.Position = new Vector2I(_win.Position.X, y);
    }

    /// <summary>Off it, quickly, and round to face it. False if she does not sit on it.</summary>
    public bool BroodDown(Action watching)
    {
        if (_brood is not { } plan || Brooding != "sit") return false;
        BroodHop(plan, "down", BroodX(plan, BroodWatch), plan.High, 0, 16, () =>
        {
            LandSquash(0.4f);
            Brooding = "watch";
            FacingRight = plan.Side < 0;
            var speed = Math.Max(0.1f, PlantSpeed);
            void Look()
            {
                if (_brood != plan) return;
                _sprite.Face(FacingRight);
                _sprite.HoldFrame(FacingRight ? "walkp_side" : "walk_side", 0);
            }
            var turn = FacingRight ? "turn_r" : "turn_l";
            if (_sprite.HasAnimation(turn)) _sprite.PlayOnce(turn, false, Look, speed); else Look();
            watching();
        });
        return true;
    }

    /// <summary>She bends down to see (degrees; 0 = straight again).</summary>
    public void BroodLean(float degrees)
    {
        if (_brood is { } plan && Brooding == "watch") _sprite.SetLean((plan.Side < 0 ? 1 : -1) * Mathf.DegToRad(degrees));
    }

    /// <summary>It is over, or was called off: she is free again.</summary>
    public void BroodOver()
    {
        if (_brood == null) return;
        _planting = false;
        EndBrood(true);
        UpdateAnimation();
        ScheduleWander();
    }

    /// <summary>Part of <see cref="EndPlant"/>: whatever cut it short.</summary>
    void EndBrood(bool done)
    {
        if (_brood is not { } plan) return;
        if (Brooding is "up" or "sit" or "down")
        {
            if (done) _tween?.Kill();
            if (State == BodyState.Ground) _win.Position = new Vector2I(_win.Position.X, GroundY());
        }
        if (Brooding == "watch") _sprite.SetLean(0f);
        _brood = null;
        Brooding = "";
        _tending = false;
        plan.Ended(done);
    }
}
