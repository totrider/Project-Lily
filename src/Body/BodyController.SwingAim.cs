using System;
using Godot;
using Lily.Platform;

namespace Lily.Body;

// Where a claw line swing takes her. Before she shoots, a number of bite points and cord lengths are tried out (the same pendulum step as
// the real swing) and the one that brings her down nearest to where she wants to be is taken: a near place gets a steep, slow swing, only
// a far one a wide and fast one. On the way she lets go at the moment her flight would come down there, so a pointer that has moved
// meanwhile is allowed for too.
public partial class BodyController
{
    /// <summary>False = the plain old swing: bite point by the length of the trip, let go at a fixed angle (for comparing, and the self-test).</summary>
    public bool HookAimsLanding { get; set; } = true;
    /// <summary>How near to her the claw may bite for a short trip (part of the height, as <see cref="HookSwingArc"/>).</summary>
    public float HookSwingSteepest { get; set; } = 0.3f;

    int _swTarget;              // where she wants to come down (desktop x)
    Vector2I _grabPlannedAt;    // where the pointer was when the swing past it was laid
    float _flingFull, _flingSpeed;
    DesktopRect? _swungOff;     // the window she stood on: she must not come straight down on it again

    /// <summary>A place she can really come down at: her window stays on the monitors.</summary>
    float LandingTarget(int x)
    {
        var screens = Screens();
        if (screens.Count == 0) return x;
        var lo = int.MaxValue; var hi = int.MinValue;
        foreach (var s in screens) { lo = Math.Min(lo, s.Position.X); hi = Math.Max(hi, s.End.X); }
        var half = _win.Size.X / 2;
        return hi - lo <= 2 * half ? x : Math.Clamp(x, lo + half, hi - half);
    }

    /// <summary>Letting go now, with the middle of her window there and this speed: where (x) does she come down on the ground at
    /// <paramref name="target"/>, and how fast?</summary>
    (float X, float Speed) ComesDown(Vector2 centre, Vector2 vel, float target)
    {
        var drop = Math.Max(0f, GroundYAt((int)target) + _win.Size.Y / 2f - centre.Y);
        var t = (-vel.Y + Mathf.Sqrt(vel.Y * vel.Y + 2f * HookGravity * drop)) / HookGravity;
        return (centre.X + vel.X * t, new Vector2(vel.X, vel.Y + HookGravity * t).Length());
    }

    /// <summary>How fast the reel flings her: just so that, let go where she always does, she comes down where she wants to be.</summary>
    float FlingSpeed()
    {
        if (!HookAimsLanding) return HookFlingSpeed;
        var cord = _hookAnchor - _hookHand;
        var from = (Vector2)_win.Position + (Vector2)_win.Size / 2f + cord * HookFlingPull;
        var target = LandingTarget(_swTarget);
        var way = cord.Normalized();
        var speed = HookFlingSpeed;
        while (speed > 600f && (ComesDown(from, way * speed, target).X - target) * Math.Sign(cord.X) > 0f) speed -= 20f;
        return speed;
    }

    /// <summary>Her speed on the cord, and the middle of her window as she hangs there.</summary>
    static Vector2 SwingVelocity(float theta, float omega, float length, float reel) =>
        new Vector2(Mathf.Cos(theta), -Mathf.Sin(theta)) * (length * omega) + new Vector2(Mathf.Sin(theta), Mathf.Cos(theta)) * reel;
    Vector2 SwingCentre(Vector2 anchor, Vector2I grip, float theta, float length) =>
        anchor + new Vector2(Mathf.Sin(theta), Mathf.Cos(theta)) * length + ((Vector2)_win.Size / 2f - grip).Rotated(-theta);

    /// <summary>The bite point and cord length whose swing brings her down nearest to <paramref name="targetX"/> without too much speed;
    /// null if no ceiling will do.</summary>
    (Vector2 Anchor, float Length)? PlanLanding(Vector2 hand, Vector2I grip, int targetX)
    {
        var side = Math.Sign(targetX - CentreX);
        if (side == 0) return null;
        var target = LandingTarget(targetX);
        var here = hand.Y - UsableRect().Position.Y;
        (Vector2, float)? best = null;
        var least = float.MaxValue;
        for (var i = 0; i <= 11; i++)
        {
            var x = hand.X + side * here * Mathf.Lerp(HookSwingSteepest, HookSwingArc.Max, i / 11f);
            var screen = ScreenAtX((int)x);
            if (x < screen.Position.X + 4 || x > screen.End.X - 4) continue;
            var anchor = new Vector2(x, screen.Position.Y);
            var height = hand.Y - anchor.Y;
            if (height < 300f) continue;
            for (var j = 0; j <= 4; j++)
            {
                var to = Mathf.Clamp(height * Mathf.Lerp(0.45f, 0.85f, j / 4f), 200f, Math.Max(200f, height - 80f));
                var off = hand - anchor;
                var length = off.Length();
                var theta0 = Mathf.Atan2(off.X, off.Y);
                var theta = theta0;
                var omega = 0f;
                var land = (X: hand.X, Speed: 0f);
                const float dt = 1f / 60f;
                for (var t = 0f; t < 4f; t += dt)
                {
                    var reel = SwingStep(anchor, grip.Y, to, dt, ref theta, ref omega, ref length);
                    if (theta * side < 0.05f) continue;
                    land = ComesDown(SwingCentre(anchor, grip, theta, length), SwingVelocity(theta, omega, length, reel), target);
                    if ((land.X - target) * side >= 0f || SwingOver(theta0, theta, omega)) break;
                }
                var cost = Math.Abs(land.X - target) + Math.Max(0f, land.Speed - 1900f) * 0.3f + Math.Max(0f, Math.Abs(theta) - 0.95f) * 300f;
                if (cost < least) { least = cost; best = (anchor, to); }
            }
        }
        return best;
    }

    /// <summary>
    /// On the cord with this speed: is this the moment to let go? When she would come down where she wants to be, or, after the pointer, as
    /// soon as she can spring at it from the air. On a swing laid to pass the pointer she holds on until she is past it.
    /// <paramref name="along"/> = the cord's angle, negative before the lowest point: she lets go after it, or a little before if the
    /// pointer has slipped away behind her, so as not to be carried on past it.
    /// </summary>
    bool LetGoNow(int side, Vector2 vel, float along)
    {
        if (!HookAimsLanding || _grabCaught || along < (_swingGrab == null ? 0.05f : -0.35f)) return false;
        var centre = (Vector2)_win.Position + _sprite.TumbleShift + (Vector2)_win.Size / 2f;
        if (_swungOff is { } w)
        {
            var drop = w.Y - (centre.Y - _win.Size.Y / 2f + BodySprite.FeetY);       // her soles above its top edge
            var x = drop <= 0f ? centre.X : centre.X + vel.X * (-vel.Y + Mathf.Sqrt(vel.Y * vel.Y + 2f * HookGravity * drop)) / HookGravity;
            if (side > 0 ? x < w.Right + 20f : x > w.X - 20f) return false;
        }
        if (_swingGrab is { } grab)
        {
            var p = grab.Pointer();
            _swTarget = p.X;
            if (_grabPlanned && ((Vector2)(p - _grabPlannedAt)).Length() < 200f * K)
                return (centre.X - p.X) * side > _sprite.FreeArmLength + SwingGrabSlack * K;      // past it, and it is not in her hand
            const float soon = 0.15f;                                    // she rights herself first
            if (grab.Pounce != null && along >= 0.05f && (p.X - centre.X - vel.X * soon) * side > 0f && PounceInReach(p)) return true;
        }
        var target = LandingTarget(_swTarget);
        return (ComesDown(centre, vel, target).X - target) * side >= 0f;
    }
}
