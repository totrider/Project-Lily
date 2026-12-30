using System;
using Godot;

namespace Lily.Body;

// Picking up what lies about on the ground (the sunflower's suns, Brain.Sunflower.cs): from one to the next, whichever the caller
// names. It counts as tending a plant (Planting): interrupted, the rest lies there and she comes back for it.
public partial class BodyController
{
    /// <summary>One thing to pick up: where it lies (or will land; desktop px), and whether it can be taken now / is still to be had.</summary>
    public sealed record GatherTarget(float X, Func<bool> Lies, Func<bool> There);

    /// <summary><see cref="Next"/> = what to pick up now (null = nothing left); <see cref="Took"/> as she takes it.</summary>
    public sealed record GatherPlan(Func<GatherTarget?> Next, Action Took, Action<bool>? Ended = null);

    GatherPlan? _gather;

    public bool Gathering => _gather != null;

    /// <summary>Off she goes. False if she cannot right now, or the first thing is not on her screen.</summary>
    public bool Gather(GatherPlan plan)
    {
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null) return false;
        var usable = UsableRect();
        if (plan.Next() is not { } first || first.X < usable.Position.X || first.X >= usable.End.X) return false;
        StopTween();
        _wander.Stop();
        _planting = true;
        _gather = plan;
        var speed = Math.Max(0.1f, PlantSpeed);
        bool Live() => _planting && _gather == plan;
        void Later(double seconds, Action then) => GetTree().CreateTimer(seconds / speed).Timeout += () => { if (Live()) then(); };

        void Go()
        {
            if (!Live() || State != BodyState.Ground) return;
            if (plan.Next() is not { } thing) { Done(); return; }
            // it lies just in front of her feet
            var half = _win.Size.X / 2;
            var right = thing.X > CentreX;
            var most = Math.Max(usable.Position.X, usable.End.X - _win.Size.X);
            var target = Math.Clamp((int)(thing.X - half + (right ? -1 : 1) * 14 * BodySprite.ArtScale), usable.Position.X, most);
            if (Math.Abs(thing.X - CentreX) < 24 * BodySprite.ArtScale) { Take(thing, 0); return; }
            WalkWithTurn(target > _win.Position.X, _win.Position.X, target, usable.Position.X, most, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Take(thing, 20), speed: 1.4f);
        }

        void Take(GatherTarget thing, int turns)
        {
            if (!Live() || State != BodyState.Ground) return;
            _wander.Stop();                            // (the walk set her roaming timer going again)
            if (!thing.There()) { Go(); return; }      // (the user was quicker)
            if ((_turning && turns-- > 0) || !thing.Lies()) { Later(0.1, () => Take(thing, turns)); return; }
            LandSquash(0.7f);                          // down for it, and up again
            plan.Took();
            Later(0.45, Go);
        }

        void Done()
        {
            _planting = false;
            _gather = null;
            UpdateAnimation();
            ScheduleWander();
            plan.Ended?.Invoke(true);
        }

        Go();
        return true;
    }

    void EndGather()
    {
        if (_gather is not { } plan) return;
        _gather = null;
        plan.Ended?.Invoke(false);
    }
}
