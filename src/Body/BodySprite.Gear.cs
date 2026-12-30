using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

public partial class BodySprite
{
    bool _wholeWindow;

    /// <summary>All of her window is let through while she holds a bow that reaches out of it (the rest of it is in <see cref="BowWindow"/>).</summary>
    public bool WholeWindow
    {
        get => _wholeWindow;
        set
        {
            if (_wholeWindow == value) return;
            _wholeWindow = value;
            if (!IsInsideTree()) return;
            if (value) ApplyHitboxAfterDraw(); else if (!_regionDeferred) ApplyHitbox();
        }
    }

    /// <summary>
    /// Her in these things, aiming a bow with it fully drawn: gives the picture for each frame of the bow and string (null: no art).
    /// She faces the way <see cref="SidePreview"/> does.
    /// </summary>
    public Func<int, Texture2D>? AimPreview(IEnumerable<string> items, string? wings, bool halo, string bow, string strip)
    {
        var worn = Clothes.Dress(items.Where(Clothes.Installed));
        var right = worn.Any(id => !Clothes.IsOwn(id) && Clothes.Find(id)!.Slots.Contains("pouch"));
        var animation = right ? "shootbodyp_side" : "shootbody_side";
        if (Rig is not { Loaded: true } rig || !_ownFrames.TryGetValue(animation, out var still) || still.Count == 0) return null;
        var (file, own) = still.Values.First();
        var body = Compose(file, own, worn);
        var beside = 0;
        if (wings != null || halo)
        {
            var width = body.GetWidth();
            body = WithExtras(body, wings, halo, animation);
            beside = (body.GetWidth() - width) / 2;
        }
        var aiming = rig.Aiming(bow, strip, body, beside, arm => Compose(arm, GD.Load<Texture2D>($"{SpriteDir}/{arm}"), worn));
        return frame =>
        {
            var picture = aiming(frame).Image();
            if (right) picture.FlipX();
            return ImageTexture.CreateFromImage(picture);
        };
    }
}
