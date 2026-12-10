using System;
using Godot;

namespace Lily.Body;

// Being talked to: a right-click on her asks for the note, and while the note is open she stays where she is and listens.
public partial class BodyController
{
    /// <summary>The user right-clicked her: they want to talk. Not raised while she is hidden or held.</summary>
    public event Action? AskedToTalk;

    /// <summary>True while the note is open: she starts nothing by herself (no wandering, no mischief, no hiding) until it is put away.</summary>
    public bool Listening { get; private set; }

    /// <summary>The top of her head on the desktop (where the note and the speech bubble go).</summary>
    public Vector2I HeadPoint => _win.Position + new Vector2I(_win.Size.X / 2, BodySprite.FeetY - BodySprite.Headroom);

    void OnTalkClick()
    {
        if (Asleep || State == BodyState.Carried) return;
        AskedToTalk?.Invoke();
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
    public string DebugTalk()
    {
        if (Asleep) return "she is hidden";
        if (State == BodyState.Carried) return "she is being held";
        if (AskedToTalk == null) return "nothing listens for a right-click (no chat in this mode)";
        AskedToTalk.Invoke();
        return "right-click: the note is asked for";
    }
}
