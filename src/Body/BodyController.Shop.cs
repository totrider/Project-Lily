using System;
using System.Collections.Generic;
using System.Linq;

namespace Lily.Body;

public partial class BodyController
{
    /// <summary>
    /// A place on the ground of her screen for the shop's sign (its middle, desktop x): not where she stands, with room for her on
    /// both sides of it, and out of the way of a window in front that reaches down to the ground. A short walk from her if it can be.
    /// Null if there is none.
    /// </summary>
    public int? SignSpot(int width, Func<float> roll)
    {
        var room = UsableRect();
        var margin = width / 2 + _win.Size.X;
        var spots = new List<int>();
        for (var x = room.Position.X + margin; x <= room.End.X - margin; x += 16)
            if (Math.Abs(x - CentreX) >= (_win.Size.X + width) / 2 && SignSpotClear(x, width)) spots.Add(x);
        if (spots.Count == 0) return null;
        var near = spots.Where(x => Math.Abs(x - CentreX) < 900 * BodySprite.UiFactor).ToList();
        if (near.Count > 0) spots = near;
        return spots[Math.Min(spots.Count - 1, (int)(roll() * spots.Count))];
    }

    /// <summary>Is a sign there still on her screen and in nobody's way?</summary>
    public bool SignSpotClear(int x, int width)
    {
        var room = UsableRect();
        if (x - width / 2 < room.Position.X || x + width / 2 > room.End.X) return false;
        return KeepClearSpan() is not { } span || x + width / 2 < span.From || x - width / 2 > span.To;
    }
}
