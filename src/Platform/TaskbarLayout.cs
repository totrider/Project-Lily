using System;
using System.Collections.Generic;

namespace Lily.Platform;

/// <summary>
/// Which stretches of a taskbar have something on them (the start button, a program's button, the tray's icons, the clock), worked
/// out from the parts an <see cref="IElementLookup"/> reports. Only rectangles are used: never what a button is or says.
/// </summary>
public static class TaskbarLayout
{
    /// <summary>
    /// The stretches of desktop x that are taken, left to right, merged where they touch. A part that has other parts inside it is
    /// only a frame round them (the strip that holds the program buttons is as wide as the taskbar, and mostly empty): it does not count.
    /// </summary>
    public static List<(int From, int To)> Busy(IReadOnlyList<UiElement> parts)
    {
        var spans = new List<(int From, int To)>();
        for (var i = 0; i < parts.Count; i++)
        {
            var p = parts[i];
            var frame = false;
            for (var j = 0; j < parts.Count && !frame; j++)
            {
                var q = parts[j];
                if (j == i || q.Width == p.Width && q.Height == p.Height && q.Left == p.Left && q.Top == p.Top) continue;
                frame = q.Left >= p.Left && q.Left + q.Width <= p.Left + p.Width && q.Top >= p.Top && q.Top + q.Height <= p.Top + p.Height;
            }
            if (!frame) spans.Add((p.Left, p.Left + p.Width));
        }
        spans.Sort((a, b) => a.From.CompareTo(b.From));
        var merged = new List<(int From, int To)>();
        foreach (var s in spans)
        {
            if (merged.Count > 0 && s.From <= merged[^1].To + 1) merged[^1] = (merged[^1].From, Math.Max(merged[^1].To, s.To));
            else merged.Add(s);
        }
        return merged;
    }
}
