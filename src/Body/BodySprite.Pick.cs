using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace Lily.Body;

// Her pickaxe made of parts: given to the swing rig and the pouch, the room it takes in her window, what flies where it bites, and
// the wardrobe's preview of her holding it.
public partial class BodySprite
{
    readonly Dictionary<string, Vector2[]> _bareHulls = new();              // the regions of the poses with a tool, without the tool
    PickSpray? _spray;

    /// <summary>What flies from the pickaxe's strikes (null until the first one).</summary>
    public PickSpray? Spray => _spray;

    /// <summary>Gives her another pickaxe (not while she holds it).</summary>
    public void SetPick(GearArt.Pickaxe pick)
    {
        if (Swinger == null) return;
        Swinger.SetPick(pick);
        var (picture, grip) = GearArt.Still(pick);
        Rig?.AddPouchItem(SwingRig.PickTool, picture, grip);
        foreach (var anim in _bareHulls.Keys) _hulls[anim] = WithTools(anim);
    }

    /// <summary>The left pick bites at a point of the window: what it throws up, besides the earth.</summary>
    public void SprayFrom(string pick, Vector2 at)
    {
        if (_spray == null) AddChild(_spray = new PickSpray());
        _spray.Strike(pick, at);
    }

    bool HoldsTools(string anim) => Swinger != null && (anim.StartsWith("swingbody") || anim.StartsWith("shootbody") && _config.ContainsKey("pouch_rig"));

    /// <summary>A pose's region with everywhere a tool gets to in it: the whole swing, or held out as it comes from the pouch.</summary>
    Vector2[] WithTools(string anim)
    {
        var points = new List<Vector2>();
        if (anim.StartsWith("swingbody")) points.AddRange(Swinger!.SweepPoints());
        else
        {
            var items = _config["pouch_rig"].AsGodotDictionary()["items"].AsGodotDictionary();
            foreach (var (tool, picture, grip) in Swinger!.Tools)
            {
                if (!items.ContainsKey(tool)) continue;
                var keys = items[tool].AsGodotDictionary()["left"].AsGodotArray();
                var last = keys[keys.Count - 1].AsGodotDictionary();
                var at = last["near"].AsGodotArray();
                var hand = new Vector2((float)at[0].AsDouble(), (float)at[1].AsDouble());
                var turn = Mathf.DegToRad((float)last["angle"].AsDouble());
                var size = picture.GetSize();
                foreach (var c in new[] { Vector2.Zero, new Vector2(size.X, 0), size, new Vector2(0, size.Y) }) points.Add(hand + (c - grip).Rotated(turn));
            }
        }
        return Geometry2D.ConvexHull(_bareHulls[anim].Concat(points.Select(FrameToWindow)).ToArray());
    }

    /// <summary>Her in these things, holding a pickaxe up in both hands: gives the picture for each frame of its loop (null: no art).</summary>
    public Func<int, Texture2D>? PickPreview(IEnumerable<string> items, string? wings, bool halo, GearArt.Pickaxe pick) =>
        Swinger is not { } rig ? null
            : HoldingPreview("swingbody", items, wings, halo, (body, left, arms) => rig.Holding(pick, body, left, arms));
}
