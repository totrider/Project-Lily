using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Her pickaxe made of parts (GearArt.Pickaxe): held by this rig like any other tool, but drawn by a node of its own.
public sealed partial class SwingRig
{
    public const string PickTool = "pickaxe";
    /// <summary>How far what flies from a strike gets: to either side of the tip, and up (frame px).</summary>
    public static readonly Vector2 SprayReach = new(27, 32);

    /// <summary>The pickaxe she has now.</summary>
    public PickLook? Look => _tools.TryGetValue(PickTool, out var t) ? t.Look : null;

    /// <summary>Gives her another pickaxe. Not while she has it in her hands: the swing going on is fitted to the old one.</summary>
    public void SetPick(GearArt.Pickaxe pick)
    {
        var old = Look;
        var (picture, grip) = GearArt.Still(pick);
        var look = new PickLook(pick);
        _tool.AddChild(look);
        var holds = _held != null && _held == _tools.GetValueOrDefault(PickTool);
        _tools[PickTool] = new Tool(picture, grip, grip + pick.ToTip, look);
        if (holds) HoldNothing();
        old?.QueueFree();
    }

    /// <summary>What a key of a swing is, by its place before or after the strike.</summary>
    public static string PhaseOf(Key[] keys, int i)
    {
        var hit = Array.FindIndex(keys, k => k.Hit);
        return hit < 0 ? "" : i > hit ? "after" : (hit - i) switch { 0 => "strike", 1 => "down", 2 => "top", _ => "lift" };
    }

    /// <summary>
    /// Her holding a pickaxe up in both hands, as a picture for each frame of the loop (for the wardrobe). <paramref name="body"/>
    /// is the armless upright body and <paramref name="arms"/> gives the arm pieces in the clothes to show;
    /// <paramref name="left"/> px were added on each side of the body's own frame.
    /// </summary>
    public Func<int, GearArt.Canvas> Holding(GearArt.Pickaxe pick, Texture2D body, int left, Func<string, Texture2D> arms)
    {
        const int ahead = 24;                                                // the pickaxe reaches out in front of her
        var off = new Vector2(left + ahead, 0);
        var near = Shoulder(0);
        var far = near + _farShoulder;
        var hand = near + new Vector2(-13f, 11f);
        var angle = Mathf.DegToRad(14f);
        var other = hand + Vector2.Left.Rotated(angle) * 9f;
        var (ne, nu, nf) = TwoBone(near, hand);
        var (fe, fu, ff) = TwoBone(far, other);
        var under = new GearArt.Canvas((int)body.GetSize().X + ahead, (int)body.GetSize().Y);
        under.Stamp(arms("bowpart_upperfar_00.png"), -_farUpper.Offset, far + off, fu);
        under.Stamp(arms("bowpart_forefar_00.png"), -_farFore.Offset, fe + off, ff);
        under.Stamp(body, Vector2.Zero, new Vector2(ahead, 0));
        Texture2D upper = arms("bowpart_uppernear_00.png"), fore = arms("bowpart_forenear_00.png");
        return frame =>
        {
            var c = under.Copy();
            pick.Stamp(c, Effects.Light ? default : GearArt.Moment.Pretend(frame), hand + off, angle);
            c.Stamp(upper, -_nearUpper.Offset, near + off, nu);
            c.Stamp(fore, -_nearFore.Offset, ne + off, nf);
            return c;
        };
    }
}
