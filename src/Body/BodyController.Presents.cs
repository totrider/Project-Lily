using System;
using Godot;

namespace Lily.Body;

// Opening a present with the user (Brain.Presents.cs): the loot box's staging without the digging and without her cube.
public partial class BodyController
{
    /// <summary>The middle of her window (desktop x).</summary>
    public int MiddleX => CentreX;

    /// <summary>How fast she walks (px/s), for what has to race her.</summary>
    public float WalkPixelsPerSecond => _sprite.SpeedOf("walk_side", WalkSpeed);

    /// <summary>
    /// She takes up a box (<see cref="DigPlan.Find"/> = closed), it rattles and opens (<see cref="DigPlan.Opened"/>) and what is in
    /// it (<see cref="DigPlan.Loot"/>) comes out. On the ground, standing idle only; anything that ends a dig ends this too.
    /// </summary>
    public bool Unwrap(DigPlan plan)
    {
        if (!IdleOnGround || _digging || _chaseActive || _leapActive || _tumbleActive || plan.Find == null || plan.Loot is not { Count: > 0 }) return false;
        StopTween();
        _wander.Stop();
        _digging = true;
        Cubing = false;
        _dig = plan;
        DigStrikes = 0;
        DigCheers = 0;
        DigPaused = false;
        DigOpened = false;
        DigLooted = 0;
        DigFed = 0;
        var low = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - 40f * K);
        _sprite.SetFindFx(plan.Glow, plan.Excitement);
        _sprite.ShowFind(plan.Find, low, 0.6f);
        _sprite.FindRegion(low, low);
        Present(plan, false);
        return true;
    }
}
