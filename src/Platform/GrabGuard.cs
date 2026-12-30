using System.Collections.Generic;

namespace Lily.Platform;

/// <summary>
/// Decides which presses belong to "let go of my pointer" and must not reach the program behind it. While she holds the pointer
/// every press of a mouse button (and of Escape) is hers alone; its release is kept too, however late it comes, and so are further
/// clicks within <see cref="Grace"/> of it (an impatient double click). A button that was already down when she took the pointer is not hers:
/// its release goes through, or that program would think it was still held. No system calls in here, so the self-test can run it.
/// </summary>
public sealed class GrabGuard
{
    public const double Grace = 0.4;

    readonly HashSet<int> _down = new();
    double _freedAt = double.NegativeInfinity;

    /// <summary>She holds the pointer.</summary>
    public bool On { get; set; }

    /// <summary>A button (or Escape) goes down. Swallow: keep it from everyone else. Frees: it is the one that takes the pointer back.</summary>
    public (bool Swallow, bool Frees) Press(int button, double now)
    {
        if (On) { _freedAt = now; return (true, _down.Add(button)); }
        if (_down.Contains(button)) return (true, false);                // Escape held down repeats itself
        if (now - _freedAt >= Grace) return (false, false);
        _down.Add(button);
        return (true, false);
    }

    /// <summary>It comes up again: true = keep that from everyone else as well.</summary>
    public bool Release(int button) => _down.Remove(button);

    /// <summary>Nothing left to keep back: the hooks can go.</summary>
    public bool Done(double now) => !On && _down.Count == 0 && now - _freedAt >= Grace;
}
