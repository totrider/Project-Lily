using System;
using Godot;

namespace Lily.Body;

// Snatching the pointer in the middle of a claw line swing. The swing is tried out beforehand (the same pendulum step as the real one)
// for a number of bite points and cord lengths, and the one that carries her free hand closest past the pointer is taken. On the way her
// free arm reaches out for it; once it is within the arm's reach she has it, and swings on. If the pointer moved away she simply lands,
// and the caller goes on from there. A swing that misses it (or never could reach it) still ends in one movement: once the pointer is
// ahead of her in the air she springs at it from her flight, else she springs again the moment she lands. The device is not packed
// away in between (it is out of sight from the moment she lets go of the cord).
public partial class BodyController
{
    /// <summary>
    /// What a swing grabs for: where the pointer is; Caught comes at the moment she has it; Cut when the swing was interrupted (picked up,
    /// hidden) and will never arrive; Pounce when she can spring at it from her flight (the caller calls <see cref="Leap"/>, which then
    /// starts in the air). Snatch false = she does not try for it on the cord, only by a pounce (debug and self-test).
    /// </summary>
    public sealed record SwingGrab(Func<Vector2I> Pointer, Action Caught, Action Cut, Action? Pounce = null, bool Snatch = true);

    /// <summary>How far away (px) the pointer may be for her to spring at it straight out of a swing, and how far if it is so low that
    /// her hands only get to it with her feet below the ground (from farther off she would seem to sink into it).</summary>
    public float PounceRange { get; set; } = 800f;
    public float PounceRangeLow { get; set; } = 440f;
    /// <summary>How often she has sprung at the pointer from the flight after a swing (for the self-test).</summary>
    public int AirPounces { get; private set; }

    Vector2? _airVel;           // set while she springs out of a flight: the speed she has

    /// <summary>Is the pointer near enough to spring at it from where she is, without running up first?</summary>
    public bool PounceInReach(Vector2I pointer)
    {
        if (!_sprite.TryGetAnchor("grab1_start", out var hand)) return false;
        var to = (Vector2)(pointer - _win.Position - hand);
        var low = pointer.Y - hand.Y > GroundYAt(pointer.X) + 40f * K;
        return to.Length() <= (low ? PounceRangeLow : PounceRange) * K;
    }

    /// <summary>In the air after letting go of the cord: with the pointer ahead of her and in reach she springs at it from there.</summary>
    bool PounceFromFlight()
    {
        if (_swingGrab is not { Pounce: { } pounce } grab || _grabCaught || Math.Abs(_hookAngle) > 0.15f) return false;      // (she rights herself first)
        if (((Vector2)_win.Position - _flyPos).Length() > 2f || !_sprite.TryGetAnchor("grab1_start", out var hand)) return false;     // still out past the top of the screen
        var p = grab.Pointer();
        var to = (Vector2)(p - _win.Position - hand);
        if (!PounceInReach(p) || to.Dot(_flyVel) < 0.25f * to.Length() * _flyVel.Length()) return false;
        var speed = _flyVel;
        _swingGrab = null;                                               // not cut short: the leap takes over
        EndHook();
        _jumping = true;                                                 // (no standing pose in between)
        SetState(BodyState.Ground);
        _jumping = false;
        _airVel = speed;
        pounce();
        _airVel = null;
        if (_leapActive) AirPounces++;
        else Fall();
        return true;
    }

    /// <summary>The nearest pointer (px, sideways) she takes a swing at, and how far past her fingertips she still gets hold of it (px).</summary>
    public float SwingGrabMinTrip { get; set; } = 450f;
    public float SwingGrabSlack { get; set; } = 26f;

    SwingGrab? _swingGrab;
    bool _grabPlanned, _grabCaught;
    float _grabReach;           // 0..1: how much her free arm points at the pointer instead of dangling

    /// <summary>True once she has snatched the pointer on the swing she is on (or was on last).</summary>
    public bool SwingCaught => _grabCaught;

    /// <summary>The bite point and cord length whose swing carries her free hand past the pointer, or null if none does.</summary>
    (Vector2 Anchor, float Length)? PlanGrab(Vector2 hand, string hang, Vector2I pointer)
    {
        var side = Math.Sign(pointer.X - hand.X);
        if (Math.Abs(pointer.X - hand.X) < SwingGrabMinTrip) return null;
        (Vector2, float)? best = null;
        var least = float.MaxValue;
        for (var i = 0; i <= 10; i++)
        {
            var height = hand.Y - UsableRect().Position.Y;
            var x = hand.X + side * height * Mathf.Lerp(HookAimsLanding ? HookSwingSteepest : HookSwingArc.Min * 0.7f, HookSwingArc.Max, i / 10f);
            var screen = ScreenAtX((int)x);
            if (x < screen.Position.X + 4 || x > screen.End.X - 4) continue;
            var anchor = new Vector2(x, screen.Position.Y);
            if (hand.Y - anchor.Y < 300f) continue;                      // no room to swing under that ceiling
            if (PlanLength(anchor, hand, hang, pointer, out var miss) is { } length && miss < least) { least = miss; best = (anchor, length); }
        }
        return best;
    }

    /// <summary>
    /// For one bite point: the cord length whose swing passes the pointer best (well within her arm's reach, and not so fast that she
    /// would fly far past it if it is gone by then); null if it stays out of her reach. <paramref name="miss"/> = how bad it is.
    /// </summary>
    float? PlanLength(Vector2 anchor, Vector2 hand, string hang, Vector2I pointer, out float miss)
    {
        miss = float.MaxValue;
        var height = hand.Y - anchor.Y;
        float? best = null;
        var most = Math.Max(200f, height - 80f);
        for (var i = 0; i <= 8; i++)
        {
            var to = Mathf.Lerp(200f, most, i / 8f);
            var off = hand - anchor;
            var length = off.Length();
            var theta0 = Mathf.Atan2(off.X, off.Y);
            var theta = theta0;
            var omega = 0f;
            var last = Vector2.Inf;
            var near = float.MaxValue;
            var side = -Math.Sign(theta0);
            var past = float.MaxValue;                                   // how far beyond the pointer she would come down
            const float dt = 1f / 60f;
            for (var t = 0f; t < 4f && !SwingOver(theta0, theta, omega); t += dt)
            {
                var reel = SwingStep(anchor, _hookPlanGripY, to, dt, ref theta, ref omega, ref length);
                var held = anchor + new Vector2(Mathf.Sin(theta), Mathf.Cos(theta)) * length;
                if (Math.Abs(held.X - pointer.X) > 450f * K && (held.X - pointer.X) * side < 0f) { last = Vector2.Inf; continue; }     // nowhere near it yet
                if (!_sprite.TryFreeReach(hang, -theta, out var shoulder, out var arm)) return null;
                var at = held + shoulder;
                var d = Away(pointer, last == Vector2.Inf ? at : last, at);
                last = at;
                if (d <= arm * 0.9f) near = Math.Min(near, Math.Max(0f, d - arm * 0.6f));
                if (HookAimsLanding && theta * side >= 0.05f && (at.X - pointer.X) * side > arm)
                {
                    past = (ComesDown(at, SwingVelocity(theta, omega, length, reel), pointer.X).X - pointer.X) * side;
                    break;                                               // (she lets go there: see LetGoNow)
                }
            }
            if (near == float.MaxValue) continue;
            var cost = near * 4f + (HookAimsLanding ? Math.Clamp(past, 0f, 2000f) * 0.2f : 0f);
            if (cost < miss) { miss = cost; best = to; }
        }
        return best;
    }

    int _hookPlanGripY => _sprite.TryGetAnchor("grab2_start", out var g) ? g.Y : _hookGrip.Y;

    static float Away(Vector2 p, Vector2 from, Vector2 to) => p.DistanceTo(Geometry2D.GetClosestPointToSegment(p, from, to));

    /// <summary>The claw has bitten: the bite point is fixed now, but the cord can still be made to fit where the pointer went meanwhile.</summary>
    void ReplanGrab()
    {
        _grabFrom = Vector2.Inf;
        if (_swingGrab != null && _grabPlanned && PlanLength(_hookAnchor, _hookHand, "grab2", _swingGrab.Pointer(), out _) is { } length) _swL1 = length;
    }

    Vector2 _grabFrom = Vector2.Inf;        // where her shoulder was a frame ago: at full speed she passes a pointer between two frames

    /// <summary>The free arm's swing for this frame: it dangles, and stretches out toward the pointer as she comes near it.</summary>
    float ReachingArm(float dt)
    {
        var want = 0f;
        var toward = _limp;
        if (_swingGrab is { Snatch: true } && !_grabCaught)
        {
            var p = (Vector2)_swingGrab.Pointer() - (Vector2)_win.Position;
            if (p.DistanceTo(_sprite.FreeShoulder) < _sprite.FreeArmLength * 5f) { want = 1f; toward = _sprite.FreeArmToward(p); _grabAim = toward; }
        }
        else toward = _grabAim;                                          // caught: the arm sinks back from where it was
        _grabReach = Mathf.MoveToward(_grabReach, want, dt / (want > 0f ? 0.12f : 0.35f));
        return Mathf.LerpAngle(_limp, toward, _grabReach * _grabReach * (3f - 2f * _grabReach));
    }

    float _grabAim;

    /// <summary>After every move on the way: is the pointer within her reach now?</summary>
    void GrabStep()
    {
        if (_swingGrab is not { Snatch: true } || _grabCaught) return;
        var p = (Vector2)_swingGrab.Pointer();
        bool got;
        if (_hookPhase == HookPhase.Flight)                              // she has let go and flies, arms up
        {
            got = Away(p, (Vector2)_win.Position + (Vector2)_win.Size / 2f + _sprite.TumbleShift, HandPoint) <= SwingGrabSlack * 1.5f * K;
        }
        else
        {
            var at = (Vector2)_win.Position + _sprite.FreeShoulder;
            got = Away(p, _grabFrom == Vector2.Inf ? at : _grabFrom, at) <= _sprite.FreeArmLength + SwingGrabSlack * K;
            _grabFrom = at;
        }
        if (!got) return;
        _grabCaught = true;
        _swingGrab.Caught();
    }
}
