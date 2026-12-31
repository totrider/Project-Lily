using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Food that is no pancake (part of Cook, BodyController.Cook.cs): loose bits are tossed and rain back into the pan one by one, a piece
// of meat lies and sizzles until it is turned over, sausages are rolled about by shaking the pan.
public partial class BodyController
{
    /// <summary><see cref="Kind"/> "toss" (with the pictures of the bits in the air, raw and done), "turn" or "shake"
    /// (<see cref="Rolled"/> = the done food lying the other way round, if it has such a picture).</summary>
    public sealed record PanMoves(string Kind, IReadOnlyList<Texture2D> TossRaw, IReadOnlyList<Texture2D> Toss, Texture2D? Rolled = null);

    /// <summary>One move of the pan, laid out on her tween.</summary>
    void PanMove(CookPlan plan, PanMoves moves, int number, Vector2 rest, Vector2 apex, float speed, Action<SwingRig.Pose> pose)
    {
        var art = BodySprite.ArtScale;
        bool Live() => _cooking && _cook == plan;
        void Then(Action act) => _tween!.TweenCallback(Callable.From(() => { if (Live()) act(); }));
        void Over(double seconds, Action<float> step) => _tween!.TweenMethod(Callable.From<float>(f => { if (Live()) step(f); }), 0f, 1f, seconds / speed);
        void Counted() { CookFlips = number; plan.Flipped?.Invoke(); }
        var first = number == 1;

        switch (moves.Kind)
        {
            case "toss":
                var bits = first ? moves.TossRaw : moves.Toss;
                // (in their picture the pan's food line is two rows from the bottom)
                var middle = rest - new Vector2(0, (bits[0].GetHeight() / 2f - 4) * art);
                Over(0.14, f => pose(SwingRig.Blend(PanRest, PanUp, f, "in")));
                Then(Counted);
                Over(0.8, f =>
                {
                    var i = Math.Min((int)(f * bits.Count), bits.Count - 1);
                    _sprite.TurnFind(i < bits.Count / 2 ? bits[i] : moves.Toss[i], middle);
                    if (f > 0.25f) pose(SwingRig.Blend(PanUp, PanRest, Mathf.Clamp((f - 0.25f) * 3f, 0f, 1f), "out"));
                });
                Then(() => { _sprite.TurnFind(plan.Golden, rest); _sprite.Chips(rest, 2); });
                _tween!.TweenInterval(GD.RandRange(0.5, 0.9) / speed);
                break;

            case "shake":
                var other = moves.Rolled ?? plan.Golden;
                Then(Counted);
                for (var k = 0; k < 4; k++)
                {
                    var (side, last) = (k % 2 == 0 ? -1f : 1f, k == 3);
                    Over(0.13, f =>
                    {
                        var x = side * 3 * Mathf.Sin(f * Mathf.Pi);
                        pose(PanRest with { Grip = PanRest.Grip + new Vector2(x, 0) });
                        _sprite.TurnFind(first && !last ? plan.Batter : f < 0.5f ? other : plan.Golden, rest + new Vector2(-x * 0.7f, -Mathf.Sin(f * Mathf.Pi)) * art);
                    });
                }
                Then(() => { pose(PanRest); _sprite.TurnFind(plan.Golden, rest); _sprite.Chips(rest, 3); });
                _tween!.TweenInterval(GD.RandRange(0.9, 1.5) / speed);
                break;

            default:                                                      // "turn"
                var before = first ? plan.Batter : plan.Golden;
                for (var k = 0; k < 4; k++)                               // it lies there and spits
                {
                    var puff = k;
                    Then(() => { _sprite.Chips(rest, 2); _sprite.TurnFind(before, rest + new Vector2(0, puff % 2 * -1) * art); });
                    _tween!.TweenInterval(0.4 / speed);
                }
                Over(0.12, f => pose(SwingRig.Blend(PanRest, PanUp, f * 0.6f, "in")));
                Then(Counted);
                Over(0.4, f =>
                {
                    var up = Mathf.Sin(f * Mathf.Pi) * Math.Min(16 * art, rest.Y - apex.Y);      // heavy: low, and over just once
                    _sprite.TurnFind(f < 0.5f ? before : plan.Golden, rest - new Vector2(0, up), Mathf.Max(0.2f, Mathf.Abs(Mathf.Cos(f * Mathf.Pi))));
                    if (f > 0.3f) pose(SwingRig.Blend(PanUp, PanRest, 0.4f + 0.6f * Mathf.Clamp((f - 0.3f) * 3f, 0f, 1f), "out"));
                });
                Then(() => { _sprite.TurnFind(plan.Golden, rest); _sprite.Chips(rest, 5); LandSquash(0.2f); });
                _tween!.TweenInterval(1.5 / speed);
                break;
        }
    }
}
