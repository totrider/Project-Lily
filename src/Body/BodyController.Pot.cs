using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// The copper pot: it stands on its iron ring over the fire, the things drop into the water, she stirs with a wooden spoon while it
// turns into the dish, tastes, stirs once more. What the dish is and what she says is the caller's (Brain.Pot.cs, Brain.Cooking.cs).
public partial class BodyController
{
    /// <summary>The pot's pictures (Art/Pipeline/lily_pot.py): the fire, ring and pot behind and before the spoon (8 frames each),
    /// what is in it (strips of 4), the spoon out of the soup and in it, her closed fist.</summary>
    public sealed record PotKit(IReadOnlyList<Texture2D> Behind, IReadOnlyList<Texture2D> Before, Texture2D Water, Texture2D Raw, Texture2D Soup,
        Texture2D Spoon, Texture2D SpoonIn, Texture2D Fist);

    // frame px, facing left: the pot's middle, the row of its rim, and the spoon (its picture's own px)
    const float PotX = 30.5f, PotRim = 87f;
    static readonly Vector2 SpoonGrip = new(26, 4);
    static readonly SwingRig.Pose TastePose = new(CookFrame, new Vector2(56, 76), 0.86f, 0f, true);

    /// <summary>What she is doing at the pot: "" (not at it, or filling it), "stir", "taste".</summary>
    public string PotStage { get; private set; } = "";

    /// <summary>Her hand and the spoon at a point of the round she stirs in (radians): the tip goes round in the soup.</summary>
    static SwingRig.Pose Stirring(float round, float lift = 0f)
    {
        var hand = new Vector2(48f + Mathf.Cos(round) * 2.5f, PotRim - 11f - lift);
        var tip = new Vector2(31f + Mathf.Cos(round) * 4f, PotRim + 2f + Mathf.Sin(round) * 1.5f - lift);
        return new SwingRig.Pose(CookFrame, hand, -Mathf.Atan2(tip.Y - hand.Y, hand.X - tip.X), 0f, true);
    }

    void BeginPot(CookPlan plan, PotKit kit, SwingRig swinger, bool right, float speed)
    {
        PotStage = "";
        bool Live() => _cooking && _cook == plan;
        void Do(Action what) => _tween!.TweenCallback(Callable.From(() => { if (Live()) what(); }));
        void Wait(double seconds) => _tween!.TweenInterval(seconds / speed);
        void During(double seconds, Action<float> what) => _tween!.TweenMethod(Callable.From<float>(f => { if (Live()) what(f); }), 0f, 1f, seconds / speed);
        void Move(SwingRig.Pose a, SwingRig.Pose b, double seconds, string ease) => During(seconds, f => _sprite.ShowSwing(SwingRig.Blend(a, b, f, ease)));
        void Hold(Texture2D spoon)
        {
            swinger.AddTool("spoon", spoon, SpoonGrip, fist: kit.Fist);
            swinger.Hold("spoon");
        }
        var x = BodySprite.FrameToWindow(new Vector2(PotX, 0)).X;
        var foot = new Vector2(right ? BodySprite.WindowSize.X - x : x, BodySprite.FeetY);
        var soup = new Vector2(foot.X, BodySprite.FrameToWindow(new Vector2(0, PotRim + 1)).Y);
        var pocket = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - 70f * K);
        var above = Stirring(0f, 9f);

        Hold(kit.Spoon);
        _sprite.ShowSwing(above);
        _sprite.SetFindFx(Colors.White, 0);                                  // the box all of it moves in
        _sprite.ShowFind(plan.Picture, soup);
        _sprite.FindRegion(foot + new Vector2(-17f * K, -8), soup + new Vector2(17f * K, -28f * K));
        _sprite.MoveFind(soup, 0.01f, 0f);
        _sprite.SetSoup(kit.Water);
        var frame = 0;
        _fireTween = CreateTween().SetLoops();
        _fireTween.TweenCallback(Callable.From(() => { if (Live()) { _sprite.ShowPot(kit.Behind[frame % 8], kit.Before[frame % 8], foot, frame); frame++; } }));
        _fireTween.TweenInterval(0.13);

        plan.Started?.Invoke();
        _tween = CreateTween();
        Wait(1.4);
        Do(() => plan.Poured?.Invoke());
        foreach (var thing in plan.Feed)
        {
            During(0.42, f => _sprite.MoveFeed(thing, pocket.Lerp(soup, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 30f * K), 0.7f));
            Do(() => { _sprite.MoveFeed(null, soup); _sprite.SetSoup(kit.Raw); });
            Wait(0.12);
        }
        Wait(0.4);

        // the spoon goes in, and round
        var rounds = GD.RandRange(5, 7);
        void Stir(int first, int count)
        {
            Do(() => { PotStage = "stir"; Hold(kit.SpoonIn); });
            Move(above, Stirring(0f), 0.25, "out");
            for (var n = first; n < first + count; n++)
            {
                var number = n;
                During(1.3, f =>
                {
                    _sprite.ShowSwing(Stirring(f * Mathf.Tau));
                    if (number <= rounds) _sprite.SetSoup(kit.Raw, kit.Soup, Mathf.Clamp(((number - 1 + f) / rounds - 0.25f) * 2f, 0f, 1f));
                });
                Do(() => { CookFlips = number; plan.Flipped?.Invoke(); });
            }
            Move(Stirring(0f), above, 0.25, "out");
            Do(() => Hold(kit.Spoon));
        }
        Stir(1, rounds);
        Do(() => PotStage = "taste");
        Move(above, TastePose, 0.5, "out");
        Do(() => plan.Tasted?.Invoke());
        Wait(1.5);
        Move(TastePose, above, 0.4, "in");
        Stir(rounds + 1, 2);
        Wait(0.4);
        Do(() => { PotStage = ""; PutOut(); _sprite.HideFind(); Turn(right, true, () => Serve(plan)); });
    }
}
