using Godot;

namespace Lily.Body;

// What the harvest moon (Brain.HarvestMoon.cs) needs of her: she stands in front of it, and what is picked flies to her pouch.
public partial class BodyController
{
    /// <summary>Her pouch (desktop px).</summary>
    public Vector2 PouchPlace => _win.Position + PouchAt;

    /// <summary>In front of what has just been put on top (not while she hides behind a window, or is hidden).</summary>
    public void StandInFront()
    {
        if (Asleep || _hiding || State != BodyState.Ground) return;
        _sensor.RaiseOverlay(OverlayHandle());
    }
}
