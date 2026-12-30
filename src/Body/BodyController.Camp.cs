using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Dishes that need no pan: food on a stick turned over the fire, a salad tossed in a bowl, sushi cut on a tree stump. They are
// goes at cooking like any other (BodyController.Cook.cs: the plan, the serving, how it ends and is cut short); only the part
// at the stove is here. What she takes and says is the caller's (Brain.Camp.cs).
public partial class BodyController
{
    /// <summary>What she works with. Kind = "stick", "bowl" or "knife". Pictures:
    /// stick: the bare stick, then the food on it raw, raw turned, done, done turned, and if it burns, burnt, burnt turned;
    /// bowl: empty, full, the heap of food alone, the leaf that lands on her head;
    /// knife: the stump, the roll, the roll in slices, the squashed roll.
    /// Show = the weapon (its id) is a very long sword: one draw, and a sixth picture, the roll with the cuts in it (BodyController.SushiShow.cs).
    /// Id names them. Knife = the blade and where her fist holds it; Dud = one she tries first that only squashes the roll.</summary>
    public sealed record CampKit(string Kind, string Id, IReadOnlyList<Texture2D> Pictures, Texture2D? Knife = null, Vector2 KnifeGrip = default,
        Texture2D? Dud = null, Vector2 DudGrip = default, Action? Mishap = null, string Show = "");

    /// <summary>Where a weapon's picture is held.</summary>
    public Vector2? WieldGrip(string weapon) => _sprite.Wielder != null && _sprite.Wielder.Weapons.TryGetValue(weapon, out var w) ? w.Grip : null;

    /// <summary>How the go at the fire, bowl or board stands: "", "fire", "burnt", "toss", "squashed", "cut"; with the long sword "draw", "still", "cut".</summary>
    public string CampStage { get; private set; } = "";

    static float CampReach => 10f * K;                                        // the fire and the stump are wider than the food

    // frame px, facing left; grips in the pictures' own px
    static readonly Vector2 StickGrip = new(27.5f, 5.5f), StickFood = new(-17, 0);
    static readonly SwingRig.Pose StickRest = new(CookFrame, new Vector2(47, 89), 0.04f, 0f, true), StickUp = new(CookFrame, new Vector2(47, 85), 0.14f, 0f, true);
    static readonly Vector2 BowlGrip = new(16, 15), BowlMiddle = new(-4.5f, -6.5f);
    const float StumpX = 32f, RollAbove = 27f;
    static readonly SwingRig.Pose KnifeUp = new(CookFrame, new Vector2(48, 83), 0.45f, 0f, true), KnifeDown = new(CookFrame, new Vector2(49, 89.5f), -0.1f, 0f, true);

    void BeginCamp(CookPlan plan, CampKit kit, SwingRig swinger, bool right, float speed)
    {
        CampStage = "";
        bool Live() => _cooking && _cook == plan;
        void Do(Action what) => _tween!.TweenCallback(Callable.From(() => { if (Live()) what(); }));
        void Wait(double seconds) => _tween!.TweenInterval(seconds / speed);
        void During(double seconds, Action<float> what) => _tween!.TweenMethod(Callable.From<float>(f => { if (Live()) what(f); }), 0f, 1f, seconds / speed);
        void Move(SwingRig.Pose a, SwingRig.Pose b, double seconds, string ease) => During(seconds, f => _sprite.ShowSwing(SwingRig.Blend(a, b, f, ease)));
        Vector2 At(Vector2 frame)
        {
            var w = BodySprite.FrameToWindow(frame);
            return right ? new Vector2(BodySprite.WindowSize.X - w.X, w.Y) : w;
        }
        Texture2D Loose(int i) => right ? CampArt.Mirrored($"{kit.Id} {i}", kit.Pictures[i]) : kit.Pictures[i];
        void Hold(Texture2D picture, Vector2 grip, SwingRig.Pose pose)
        {
            swinger.AddTool("camp", picture, grip);
            swinger.Hold("camp");
            _sprite.ShowSwing(pose);
        }
        void Room(Vector2 a, Vector2 b)                                      // the box everything here moves in
        {
            _sprite.SetFindFx(Colors.White, 0);
            _sprite.ShowFind(plan.Picture, a);
            _sprite.FindRegion(a, b);
            _sprite.MoveFind(a, 0.01f, 0f);
        }
        var pocket = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - 70f * K);
        // everything that goes in flies out of her pouch, one by one
        void Feed(Vector2 to, float size, Action<int> landed)
        {
            for (var i = 0; i < plan.Feed.Count; i++)
            {
                var (n, picture) = (i, plan.Feed[i]);
                During(0.42, f => _sprite.MoveFeed(picture, pocket.Lerp(to, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 30f * K), size));
                Do(() => { _sprite.MoveFeed(null, to); landed(n); });
                Wait(0.12);
            }
        }
        void Finish() => Do(() => { PutOut(); _sprite.HideFind(); CampStage = ""; Turn(right, true, () => Serve(plan)); });

        void Roast()
        {
            var food = At(StickRest.Grip + StickFood);
            var fireAt = new Vector2(food.X, BodySprite.FeetY);
            Hold(kit.Pictures[0], StickGrip, StickRest);
            Room(fireAt + new Vector2(-CampReach, -8), food + new Vector2(CampReach, -26f * K));
            var frame = 0;
            _fireTween = CreateTween().SetLoops();
            _fireTween.TweenCallback(Callable.From(() => { if (Live()) _sprite.ShowFire(plan.Fire[frame++ % plan.Fire.Count], fireAt, behind: true); }));
            _fireTween.TweenInterval(0.13);
            plan.Started?.Invoke();
            _tween = CreateTween();
            Wait(1.4);
            Do(() => plan.Poured?.Invoke());
            Feed(food, 0.7f, n => Hold(CampArt.Partly(kit.Id, kit.Pictures[0], kit.Pictures[1], n + 1 == plan.Feed.Count ? 0 : 2 + 5 * Mathf.RoundToInt(4f * (plan.Feed.Count - n - 1) / plan.Feed.Count)), StickGrip, StickRest));
            Do(() => CampStage = "fire");
            Wait(1.0);
            var turns = Math.Max(2, plan.Flips);
            for (var n = 1; n <= turns; n++)
            {
                var number = n;
                Move(StickRest, StickUp, 0.18, "out");
                Do(() =>
                {
                    CookFlips = number;
                    Hold(kit.Pictures[(number * 2 > turns ? 3 : 1) + number % 2], StickGrip, StickUp);
                    plan.Flipped?.Invoke();
                });
                Move(StickUp, StickRest, 0.22, "in");
                Do(() => _sprite.Chips(food, 2));
                Wait(GD.RandRange(0.8, 1.3));
            }
            if (kit.Pictures.Count > 6)                                      // she looks away for a moment
            {
                Wait(0.8);
                Do(() => { CampStage = "burnt"; Hold(kit.Pictures[5], StickGrip, StickRest); _sprite.Chips(food, 8); kit.Mishap?.Invoke(); });
                for (var shake = 0; shake < 3; shake++) { Move(StickRest, StickUp, 0.09, "out"); Move(StickUp, StickRest, 0.09, "in"); }
                Do(() => Hold(kit.Pictures[6], StickGrip, StickRest));
                Wait(1.8);
            }
            Finish();
        }

        void Toss()
        {
            var hand = swinger.Shoulder(0) + new Vector2(-17, 6);
            var rest = new SwingRig.Pose(0, hand, 0f, 6f);
            var low = rest with { Grip = hand + new Vector2(0, 4) };
            var high = rest with { Grip = hand + new Vector2(0, -4) };
            Hold(kit.Pictures[0], BowlGrip, rest);
            var bowl = At(hand + BowlMiddle);
            var mouth = bowl + new Vector2(0, -4f * K);
            var head = At(new Vector2(57, _sprite.FeetRow - 90));
            var top = new Vector2(bowl.X + (right ? 7f : -7f) * K, bowl.Y - 34f * K);      // clear of her snout
            Room(new Vector2(top.X, bowl.Y), new Vector2(head.X, Math.Min(top.Y, head.Y - 8f * K)));
            plan.Started?.Invoke();
            _tween = CreateTween();
            Wait(1.4);
            Do(() => plan.Poured?.Invoke());
            Feed(mouth, 0.7f, n => { _sprite.Chips(mouth, 1); if (n + 1 == plan.Feed.Count) Hold(kit.Pictures[1], BowlGrip, rest); });
            Do(() => CampStage = "toss");
            Wait(0.7);
            for (var n = 1; n <= Math.Max(1, plan.Flips); n++)
            {
                var number = n;
                Move(rest, low, 0.2, "out");
                Move(low, high, 0.1, "in");
                // up it goes, out of the bowl, and falls back in
                Do(() => { CookFlips = number; Hold(kit.Pictures[0], BowlGrip, high); plan.Flipped?.Invoke(); });
                During(0.55, f =>
                {
                    _sprite.TurnFind(Loose(2), bowl.Lerp(top, Mathf.Sin(f * Mathf.Pi)) + new Vector2(0, -4f * K * (1f - f)));
                    _sprite.ShowSwing(SwingRig.Blend(high, rest, f, "out"));
                });
                Do(() => { _sprite.MoveFind(bowl, 0.01f, 0f); Hold(kit.Pictures[1], BowlGrip, rest); _sprite.Chips(mouth, 1); });
                Wait(GD.RandRange(0.4, 0.8));
            }
            if (plan.Head)                                                   // one leaf did not come down in the bowl
            {
                During(0.6, f => _sprite.MoveFeed(kit.Pictures[3], mouth.Lerp(head, f) + new Vector2(Mathf.Sin(f * 9f) * 4f * K, -Mathf.Sin(f * Mathf.Pi) * 12f * K)));
                Do(() => { LandSquash(0.2f); plan.OnHead?.Invoke(); });
                Wait(2.4);
                During(0.4, f => _sprite.MoveFeed(kit.Pictures[3], head.Lerp(mouth, f), 1f - 0.3f * f));
                Do(() => _sprite.MoveFeed(null, mouth));
            }
            Wait(0.5);
            Finish();
        }

        void Slice()
        {
            var foot = At(new Vector2(StumpX, 0)) with { Y = BodySprite.FeetY };
            var roll = foot - new Vector2(0, RollAbove * K);
            var (blade, grip) = kit.Dud != null ? (kit.Dud, kit.DudGrip) : (kit.Knife!, kit.KnifeGrip);
            Hold(blade, grip, KnifeUp);
            Room(foot + new Vector2(-CampReach, -8), roll + new Vector2(CampReach, -34f * K));
            _sprite.SetFindBehind(true);                                     // the blade comes down in front of the roll
            _sprite.ShowFire(kit.Pictures[0], foot, behind: true);
            plan.Started?.Invoke();
            _tween = CreateTween();
            Wait(1.4);
            Do(() => plan.Poured?.Invoke());
            Feed(roll, 0.7f, n => { if (n + 1 == plan.Feed.Count) _sprite.TurnFind(Loose(1), roll); });
            Wait(0.8);
            void Chop(int number, bool cuts)
            {
                Move(KnifeUp, KnifeDown, 0.09, "in");
                Do(() => { if (cuts) CookFlips = number; _sprite.Chips(roll, 2); if (cuts) plan.Flipped?.Invoke(); });
                Wait(0.08);
            }
            if (kit.Dud != null)
            {
                Chop(0, false);
                Move(KnifeDown, KnifeUp, 0.25, "out");
                Chop(0, false);
                Do(() => { CampStage = "squashed"; _sprite.TurnFind(Loose(3), roll); kit.Mishap?.Invoke(); });
                Wait(2.6);
                Move(KnifeDown, KnifeUp, 0.3, "out");
                Do(() => { Hold(kit.Knife!, kit.KnifeGrip, KnifeUp); _sprite.TurnFind(Loose(1), roll); });      // a real one, and the roll rolled again
                Wait(0.9);
            }
            var cutsInAll = Math.Max(2, plan.Flips);
            for (var n = 1; n <= cutsInAll; n++)
            {
                Chop(n, true);
                if (n == cutsInAll) Do(() => { CampStage = "cut"; _sprite.TurnFind(Loose(2), roll); });
                Move(KnifeDown, KnifeUp, 0.25, "out");
                Wait(GD.RandRange(0.25, 0.6));
            }
            Wait(0.9);
            Finish();
        }

        if (kit.Kind == "stick") Roast();
        else if (kit.Kind == "bowl") Toss();
        else if (kit.Show.Length == 0 || !BeginShow(plan, kit, swinger, right, speed)) Slice();
    }
}
