using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// Up and over the top of the screen (the beanstalk). A window half off every monitor shows unpainted strips when it comes back, and on
// a desktop with a monitor above she would be seen there: so her window stays on the screen, she is drawn further up inside
// it, and what is above a line (in the cloud) is cut from the window's region.
public partial class BodySprite
{
    float _lifted;
    float? _ceiling;

    /// <summary>She is drawn <paramref name="lift"/> px further up in her window, and nothing above <paramref name="ceiling"/> (window px) shows. (0, null) = as ever.</summary>
    public void SetClimb(float lift, float? ceiling)
    {
        if (_lifted == lift && _ceiling == ceiling) return;
        (_lifted, _ceiling) = (lift, ceiling);
        if (IsInsideTree()) GetViewport().CanvasTransform = new Transform2D(0, new Vector2(0, -lift));
        if (_shownWhole.Length >= 3) ShowRegion(_shownWhole);
    }

    /// <summary>Nothing of her can be seen: she is over the ceiling.</summary>
    public bool OverCeiling => _ceiling is { } line && FeetY + RegionPad - _lifted <= line;

    Vector2[] _shownWhole = Array.Empty<Vector2>();          // the region as if she were not climbing

    void ShowRegion(Vector2[] region)
    {
        _shownWhole = region;
        if (region.Length >= 3 && (_lifted != 0 || _ceiling != null))
        {
            var top = Math.Max(0, _ceiling ?? 0);
            region = Below(region.Select(p => p - new Vector2(0, _lifted)).ToArray(), top);
            if (region.Length < 3) region = new[] { new Vector2(0, 0), new Vector2(2, 0), new Vector2(0, 2) };
        }
        _shownRegion = region;
        DisplayServer.WindowSetMousePassthrough(region);
    }

    /// <summary>What of an outline is below a level line.</summary>
    public static Vector2[] Below(Vector2[] outline, float line)
    {
        var kept = new List<Vector2>();
        for (var i = 0; i < outline.Length; i++)
        {
            var (a, b) = (outline[i], outline[(i + 1) % outline.Length]);
            if (a.Y > line) kept.Add(a);
            if (a.Y > line != b.Y > line) kept.Add(a.Lerp(b, (line - a.Y) / (b.Y - a.Y)));
        }
        return kept.ToArray();
    }
}
