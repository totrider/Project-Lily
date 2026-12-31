using System;
using Godot;

namespace Lily.Body;

// Her sitting on the bucket with her fishing rod, for the wardrobe. (At the pond she is posed by BodyController.Fish.cs, the rod drawn by FishingWindow.)
public sealed partial class SwingRig
{
    /// <summary>The body still that sits (lily_swing's).</summary>
    public const int SeatStill = 7;
    /// <summary>The bucket's middle, from her near shoulder (frame px).</summary>
    public const float BucketX = 7;

    /// <summary>
    /// Her fishing, as a picture for each of the 24 frames of a loop: the bobber hangs from the rod, so all of it is seen.
    /// See <see cref="Holding"/> for the rest.
    /// </summary>
    public Func<int, GearArt.Canvas> Angling(GearArt.Tackle tackle, Texture2D bucket, Texture2D fist, Texture2D body, int left, Func<string, Texture2D> arms)
    {
        const float tilt = 0.42f;
        var near = Shoulder(SeatStill);
        var hand = near + new Vector2(-15f, 7f);
        var tip = tackle.TipFrom(hand, tilt);
        var ahead = Math.Max(0, Mathf.CeilToInt(tackle.Bobber.Size.X / 2f + 5f - tip.X - left));
        var off = new Vector2(left + ahead, 0);
        var far = near + _farShoulder;
        var other = hand + Vector2.Left.Rotated(tilt) * -5f;
        var (ne, nu, nf) = TwoBone(near, hand);
        var (fe, fu, ff) = TwoBone(far, other);
        var under = new GearArt.Canvas((int)body.GetSize().X + ahead, (int)body.GetSize().Y);
        under.Stamp(bucket, new Vector2(bucket.GetWidth() / 2f, bucket.GetHeight()), new Vector2(near.X + BucketX, GroundRow) + off);
        under.Stamp(arms("bowpart_upperfar_00.png"), -_farUpper.Offset, far + off, fu);
        under.Stamp(arms("bowpart_forefar_00.png"), -_farFore.Offset, fe + off, ff);
        under.Stamp(body, Vector2.Zero, new Vector2(ahead, 0));
        Texture2D upper = arms("bowpart_uppernear_00.png"), fore = arms("bowpart_forenear_00.png");
        return frame =>
        {
            var c = under.Copy();
            var sway = Effects.Light ? 0f : Mathf.Sin(frame / 24f * Mathf.Tau);
            var knot = (tip + new Vector2(sway * 2.5f, 26f) + off).Round() + new Vector2(0.5f, 0.5f);
            c.Lay(tackle.Line, Effects.Light ? 0 : frame, knot, tip + off);
            c.Stamp(tackle.Bobber.Sheet, tackle.Bobber.Region(GearArt.BobLook.Air, frame), tackle.Bobber.Ties[0], knot);
            c.Stamp(tackle.Rod.Sheet, tackle.Rod.Region(frame), tackle.Rod.Grip, hand + off, tilt);
            c.Stamp(upper, -_nearUpper.Offset, near + off, nu);
            c.Stamp(fore, -_nearFore.Offset, ne + off, nf);
            c.Stamp(fist, fist.GetSize() / 2f, hand + off);
            return c;
        };
    }
}
