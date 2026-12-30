using System;
using Godot;

namespace Lily.Body;

// Being talked to: a right-click on her asks for her menu, during which she stands still, and while the note is open she stays where she is
// and listens.
public partial class BodyController
{
    /// <summary>The user right-clicked her, at this place on the desktop: her menu is wanted. Not raised while she is hidden or held.</summary>
    public event Action<Vector2I>? AskedForMenu;

    /// <summary>True while her menu is open: she starts nothing by herself, but nobody is talking to her yet (a nap goes on).</summary>
    public bool HeldStill { get; private set; }
    bool _wanderHeld;                                   // her next stroll was due or asked for meanwhile

    /// <summary>
    /// Her menu was opened or closed. Held still, a stroll of her own is broken off (she turns to the front where she is); anything
    /// else she is doing is finished first. Afterwards she goes on as before.
    /// </summary>
    public void HoldStill(bool on)
    {
        if (HeldStill == on) return;
        if (on)
        {
            var stroll = _strolling && CanAct && (_walking || _turning) && !_chaseActive && !_leapActive;
            _wanderHeld = stroll || !_wander.IsStopped();
            HeldStill = true;
            _wander.Stop();
            if (!stroll) return;
            var side = _walking;
            var look = FacingRight;
            StopTween();
            if (side) Turn(look, true, UpdateAnimation); else UpdateAnimation();
            return;
        }
        HeldStill = false;
        if (_wanderHeld && !Asleep && State is BodyState.Ground or BodyState.Perched && !_walking) ScheduleWander();
        _wanderHeld = false;
    }

    /// <summary>True while the note is open: she starts nothing by herself (no wandering, no mischief, no hiding) until it is put away.</summary>
    public bool Listening { get; private set; }

    /// <summary>The top of her head on the desktop (where the note and the speech bubble go).</summary>
    public Vector2I HeadPoint => _win.Position + new Vector2I(_win.Size.X / 2, BodySprite.FeetY - BodySprite.Headroom);

    void OnMenuClick()
    {
        if (Asleep || State == BodyState.Carried) return;
        AskedForMenu?.Invoke(Pointer());
    }

    /// <summary>
    /// The note was opened or put away. Listening, she finishes what she is doing (a walk, a jump) and then stands still; picking
    /// her up and dropping her still work. Afterwards she roams again, if she is allowed to.
    /// </summary>
    public void Listen(bool on)
    {
        if (Listening == on) return;
        Listening = on;
        if (on) { _wander.Stop(); WakeUp(); }           // talked to in her sleep: she gets up
        else if (!Asleep && State is BodyState.Ground or BodyState.Perched && !_walking) ScheduleWander();
    }

    /// <summary>Debug: as if she had been right-clicked.</summary>
    public string DebugMenu()
    {
        if (Asleep) return "she is hidden";
        if (State == BodyState.Carried) return "she is being held";
        if (AskedForMenu == null) return "nothing listens for a right-click in this mode";
        AskedForMenu.Invoke(HeadPoint);
        return "right-click: her menu is asked for";
    }
}
