using System;
using Godot;

namespace Lily.Body;

// Her mood's say in what she does by herself. The body knows nothing of moods: whoever holds one (the Brain) hands in a
// factor per kind of thing, and is told when she picked something by her own dice. Things started from the debug window
// never pass here, so they neither depend on her mood nor cost her anything.
public partial class BodyController
{
    /// <summary>
    /// The factor on a chance or a length for a kind of thing: "sit", "stroll", "climb", "hide", "hop", "leave", "dig", "prop",
    /// "pause" (the time between wanders), "sit_length". Null = 1 for everything.
    /// </summary>
    public Func<string, double>? Leaning { get; set; }

    /// <summary>She started something by her own choice at a wander (the kind, as for <see cref="Leaning"/>).</summary>
    public event Action<string>? DidOnHerOwn;

    double LeanOf(string kind) => Leaning?.Invoke(kind) ?? 1;

    double Odds(string kind, double chance) => Leaning == null ? chance : chance * Leaning(kind);

    bool Took(string kind)
    {
        DidOnHerOwn?.Invoke(kind);
        return true;
    }

    /// <summary>True when her mood makes her stay where she is instead of strolling on.</summary>
    bool StaysPut()
    {
        if (Leaning == null) return false;
        var f = Leaning("stroll");
        return f < 1 && GD.Randf() >= f;
    }

    /// <summary>Debug: as if she had just been handled this way while held ("shaken", "spun", "spun_hard", "upside_down").</summary>
    public string DebugHandled(string kind)
    {
        Handled?.Invoke(kind);
        return $"as if she had been {kind.Replace('_', ' ')}";
    }
}
