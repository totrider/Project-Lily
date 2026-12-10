using System;
using Godot;

namespace Lily.Body;

// Staying around one spot. While it is on she does not roam: no climbing, hiding, digging, crossing to another monitor or
// visiting windows. She shuffles about on the ground within a short stretch around the spot, stands a while, sits down now
// and then, and comes back to it when she was carried or thrown elsewhere. Used while the user is being introduced to her
// (her talk after the crystal, the contract on the table); roaming begins when that is over.
public partial class BodyController
{
    /// <summary>The middle of the stretch she keeps to (screen x), or null while she roams freely.</summary>
    public int? NearX { get; private set; }
    /// <summary>How far to either side of <see cref="NearX"/> her middle may go.</summary>
    public int NearRadius { get; private set; }
    public bool StayingNear => NearX != null;

    public const int NearRadiusDefault = 260;
    /// <summary>At a wander inside the stretch: the chance that she sits down (where the ground can be sat on).</summary>
    public double NearSitChance { get; set; } = 0.25;
    /// <summary>At a wander inside the stretch: the chance that she just stays where she stands.</summary>
    public double NearStayChance { get; set; } = 0.3;

    /// <summary>From now on she keeps to the ground around this spot. What she is doing is finished first.</summary>
    public void StayNear(int x, int radius = NearRadiusDefault)
    {
        NearX = x;
        NearRadius = Math.Max(40, radius);
    }

    /// <summary>She roams as usual again.</summary>
    public void RoamFreely() => NearX = null;

    /// <summary>Where her window's left edge may be while she keeps to her spot (on the screen she is on).</summary>
    (int Lo, int Hi) NearSpan()
    {
        var usable = UsableRect();
        var half = _win.Size.X / 2;
        int min = usable.Position.X, max = usable.End.X - _win.Size.X;
        if (NearX is not { } x || x < usable.Position.X || x > usable.End.X)
        {
            // she ended up on another monitor (carried or thrown there): the spot is where she is now
            x = Math.Clamp(CentreX, usable.Position.X + half, Math.Max(usable.Position.X + half, usable.End.X - half));
            if (NearX != null) NearX = x;
        }
        var lo = Math.Clamp(x - NearRadius - half, min, Math.Max(min, max));
        var hi = Math.Clamp(x + NearRadius - half, min, Math.Max(min, max));
        return (lo, hi);
    }

    /// <summary>The wander timer fired while she keeps to her spot.</summary>
    void WanderNear()
    {
        if (State == BodyState.Perched)
        {
            if (_sit != null || _hiding) return;
            Fall();                                               // put on a window by hand: she comes down again
            return;
        }
        if (State != BodyState.Ground || _hiding || SettleOnMovedGround()) return;
        var (lo, hi) = NearSpan();
        var from = _win.Position.X;
        var half = _win.Size.X / 2;
        var inside = from >= lo && from <= hi;
        if (inside)
        {
            if (GD.Randf() < NearSitChance && TaskbarSeat(CentreX) is { } seat && seat - half >= lo && seat - half <= hi && SitOnTaskbar()) return;
            if (GD.Randf() < NearStayChance) { ScheduleWander(); return; }
        }
        var target = GD.RandRange(lo, hi);
        if (inside && Math.Abs(target - from) < 40) { ScheduleWander(); return; }
        if (target == from) { ScheduleWander(); return; }
        var usable = UsableRect();
        WalkWithTurn(target > from, from, target, usable.Position.X, usable.End.X - _win.Size.X, x =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
        });
    }

    /// <summary>Debug: keep to the spot she is at now, or roam again.</summary>
    public string DebugStayNear()
    {
        if (StayingNear) { RoamFreely(); return "she roams freely again"; }
        StayNear(CentreX);
        return $"she keeps to the ground within {NearRadius} px of x {NearX} (press again to let her roam)";
    }
}
