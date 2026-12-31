using System;
using Godot;

namespace Lily.Body;

// Snatching the pointer in the middle of a claw line swing. The swing is tried out beforehand (the same pendulum step as the real one)
// for a number of bite points and cord lengths, and the one that carries her free hand closest past the pointer is taken. On the way her
// free arm reaches out for it; once it is within the arm's reach she has it, and swings on. If the pointer moved away she simply lands,
// and the caller goes on from there on foot.
public partial class BodyController
{
    /// <summary>
    /// What a swing grabs for: where the pointer is; Caught comes at the moment she has it; Cut when the swing was interrupted (picked up,
    /// hidden) and will never arrive.
    /// </summary>
    public sealed record SwingGrab(Func<Vector2I> Pointer, Action Caught, Action Cut);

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
            var x = hand.X + side * height * Mathf.Lerp(HookSwingArc.Min * 0.7f, HookSwingArc.Max, i / 10f);
            var screen = ScreenAtX((int)x);
            if (x < screen.Position.X + 4 || x > screen.End.X - 4) continue;
            var anchor = new Vector2(x, screen.Position.Y);
            if (hand.Y - anchor.Y < 300f) continue;                      // no room to swing under that ceiling
            if (PlanLength(anchor, hand, hang, pointer, out var miss) is { } length && miss < least) { least = miss; best = (anchor, length); }
        }
        return best;
    }

    /// <summary>For one bite point: the cord length whose swing passes nearest to the pointer; null if it stays out of her arm's reach.</summary>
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
            const float dt = 1f / 60f;
            for (var t = 0f; t < 4f && !SwingOver(theta0, theta, omega); t += dt)
            {
                SwingStep(anchor, _hookPlanGripY, to, dt, ref theta, ref omega, ref length);
                if (!_sprite.TryFreeReach(hang, -theta, out var shoulder, out var arm)) return null;
                var at = anchor + new Vector2(Mathf.Sin(theta), Mathf.Cos(theta)) * length + shoulder;
                var d = Away(pointer, last == Vector2.Inf ? at : last, at);
                last = at;
                if (d <= arm * 0.9f && d < miss) { miss = d; best = to; }
            }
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
        if (_swingGrab != null && !_grabCaught)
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
        if (_swingGrab == null || _grabCaught) return;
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
