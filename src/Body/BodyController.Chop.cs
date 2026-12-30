using System;
using Godot;

namespace Lily.Body;

// Clearing a crystal field on the taskbar with her pickaxe: from pod to pod, whichever the caller names next (Brain.Tiberium.cs).
// At each one she stands beside it, takes the pickaxe out of her pouch, strikes until it breaks and puts it away. It counts as
// tending a plant (Planting): what is left stands and waits when she is interrupted, and she comes back for it.
public partial class BodyController
{
    /// <summary>One pod to break: its middle (desktop px), half its width (px), how many strikes, and whether she had best stand to its left.</summary>
    public sealed record ChopTarget(float X, float Half, int Strikes, bool FromLeft, Func<bool> There);

    /// <summary><see cref="Next"/> = the pod to break now (null = none left); <see cref="Struck"/> on each strike (true = the one that breaks it).</summary>
    public sealed record ChopPlan(Func<ChopTarget?> Next, Action<bool> Struck, Action<bool>? Ended = null);

    ChopPlan? _chop;

    /// <summary>True while she is clearing a field.</summary>
    public bool Chopping => _chop != null;
    /// <summary>Strikes at crystals in the field going on (or the last one).</summary>
    public int ChopStrikes { get; private set; }

    /// <summary>
    /// Is there room for part of a field at <paramref name="at"/>, <paramref name="width"/> px wide: free taskbar on the same screen as
    /// <paramref name="centre"/>, with room for her beside it?
    /// </summary>
    public bool FieldSpotClear(Vector2 at, int width, Vector2 centre)
    {
        foreach (var raw in _screensRaw())
        {
            if (centre.X < raw.Position.X || centre.X >= raw.End.X) continue;
            var margin = BodySprite.WindowSize.X / 2;
            return at.X >= raw.Position.X + margin && at.X <= raw.End.X - margin && PlantSpotClear(at, width);
        }
        return false;
    }

    /// <summary>How high the taskbar under a patch is (px).</summary>
    public int TaskbarDepth(Vector2 foot)
    {
        foreach (var raw in _screensRaw()) if (foot.X >= raw.Position.X && foot.X < raw.End.X) return Math.Max(0, TaskbarHeight(raw));
        return 0;
    }

    /// <summary>She goes to work on the field. False if she cannot right now.</summary>
    public bool ChopField(ChopPlan plan)
    {
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null
            || _sprite.Swinger is not { Loaded: true } swinger || !swinger.Swings.TryGetValue("dig", out var drawn) || !_sprite.HasAnimation("swingbody_side")) return false;
        var usable = UsableRect();
        if (plan.Next() is not { } first || first.X < usable.Position.X || first.X >= usable.End.X) return false;

        TakePick();
        StopTween();
        _wander.Stop();
        _planting = true;
        _chop = plan;
        ChopStrikes = 0;
        var swing = swinger.Fitted(drawn, drawn.Tool);
        var speed = Math.Max(0.1f, PlantSpeed) * 1.5f;                   // brisk: there is a whole field to do
        var rig = _sprite.Rig;
        var fromPouch = rig is { HasPouch: true } && rig.HasPouchItem(swing.Tool) && _sprite.HasAnimation("shootbody_side");
        var aim = fromPouch ? rig!.ReadyAim(swing.Tool) : 0f;
        var start = fromPouch ? new SwingRig.Pose(0, rig!.ReadyGrip(aim), aim, 0f) : swing.Ready;
        var bite = BodySprite.FrameToWindow(swinger.StrikeOf(swing)).X;       // where in her window the tip lands, facing left
        var wide = BodySprite.WindowSize.X;
        bool Live() => _planting && _chop == plan;

        void Go()
        {
            if (!Live()) return;
            if (plan.Next() is not { } pod) { Done(); return; }
            // she stands so that the tip comes down on the near side of the pod
            int XFor(bool right) => (int)(pod.X + (right ? -1 : 1) * pod.Half * 0.45f - (right ? wide - bite : bite));
            bool Fits(int x) => x >= usable.Position.X && x + _win.Size.X <= usable.End.X;
            var right = pod.FromLeft ? Fits(XFor(true)) || !Fits(XFor(false)) : !Fits(XFor(false)) && Fits(XFor(true));
            var target = Math.Clamp(XFor(right), usable.Position.X, Math.Max(usable.Position.X, usable.End.X - _win.Size.X));
            if (Math.Abs(_win.Position.X - target) < 8) { Arrive(pod, right, target, 0); return; }
            WalkWithTurn(target > _win.Position.X, _win.Position.X, target, usable.Position.X, usable.End.X - _win.Size.X, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Arrive(pod, right, target, 20), speed: 1.3f);
        }

        void Arrive(ChopTarget pod, bool right, int target, int waits)
        {
            if (!Live() || State != BodyState.Ground) return;
            _wander.Stop();
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => Arrive(pod, right, target, waits - 1); return; }
            _win.Position = new Vector2I(target, _win.Position.Y);
            if (!pod.There()) { Go(); return; }                         // (the user was quicker)
            if (fromPouch) TakeOut(swing.Tool, right, () => aim, speed, () => Swing(pod, right));
            else Turn(right, false, () => Swing(pod, right));
        }

        void Swing(ChopTarget pod, bool right)
        {
            if (!Live()) return;
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(SwingBody(right));
            swinger.Hold(swing.Tool);
            _sprite.ShowSwing(start);
            if (rig != null) rig.PouchMode = false;
            Strike(pod, right, 1, start);
        }

        void Strike(ChopTarget pod, bool right, int number, SwingRig.Pose from)
        {
            if (!Live()) return;
            var last = number >= pod.Strikes;
            var goes = pod.There();
            _tween = CreateTween();
            for (var i = 0; goes && i < swing.Keys.Length; i++)
            {
                var (a, k) = (from, swing.Keys[i]);
                var (phase, lifts) = (SwingRig.PhaseOf(swing.Keys, i), i == 0);
                _tween.TweenMethod(Callable.From<float>(f =>
                {
                    if (!Live()) return;
                    _sprite.ShowSwing(SwingRig.Blend(a, k.Pose, f, k.Ease));
                    swinger.Look?.Go(phase, f, lifts);
                }), 0f, 1f, (number == 1 && i == 0 ? Math.Max(k.Seconds, 0.24f) : k.Seconds) / speed * 1.2f);
                if (k.Hit) _tween.TweenCallback(Callable.From(() =>
                {
                    if (!Live() || !pod.There()) return;
                    ChopStrikes++;
                    _sprite.Chips(_sprite.SwingStrikeInWindow(), 3);
                    swinger.Look?.Struck();
                    plan.Struck(last);
                }));
                from = k.Pose;
            }
            _tween.TweenCallback(Callable.From(() => swinger.Look?.Go("", 1f)));
            if (goes && !last)
            {
                _tween.TweenInterval(GD.RandRange(0.04, 0.16) / speed);
                _tween.TweenCallback(Callable.From(() => Strike(pod, right, number + 1, from)));
                return;
            }
            var end = from;
            _tween.TweenInterval(0.25 / speed);
            _tween.TweenMethod(Callable.From<float>(f => { if (Live()) _sprite.ShowSwing(SwingRig.Blend(end, start, f, "out")); }), 0f, 1f, 0.2 / speed);
            _tween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                if (!fromPouch) { Turn(right, true, Go); return; }
                _sprite.Play(ShootBody(right));
                PutBack(swing.Tool, right, aim, speed, () => Turn(right, true, Go));
            }));
        }

        void Done()
        {
            if (!Live()) return;
            _planting = false;
            _chop = null;
            UpdateAnimation();
            ScheduleWander();
            plan.Ended?.Invoke(true);
        }

        Go();
        return true;
    }

    void EndChop()
    {
        if (_chop is not { } plan) return;
        _chop = null;
        plan.Ended?.Invoke(false);
    }
}
