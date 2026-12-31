using System;
using Godot;

namespace Lily.Body;

// The bomb flower is ripe (part of TendPlant, BodyController.Plant.cs; what it means is Brain.Bomb.cs). She plucks it, holds it over her head
// and is proud of it, until she notices that its wick burns. A moment of panic, then she throws it as far as she can and ducks until it has
// gone off. From the moment it is in her hands until it has left them it is a scene; after the throw she can be picked up as ever, the bomb
// (BombWindow) needs nobody.
public partial class BodyController
{
    /// <summary><see cref="Aim"/>: where it is to land (desktop px). <see cref="Moment"/>: "look", "out", "proud", "lit", "notice", "throw", "over" as they come.</summary>
    public sealed record BombPlan(BombWindow Window, Func<float> Aim, Action<string> Moment);

    Action? _bombOver;

    /// <summary>What she is doing about it: "pull", "proud", "panic", "duck", "look"; "" = nothing.</summary>
    public string Bombing { get; private set; } = "";

    void PickBomb(TendPlan plan, BombPlan bomb, bool right, SwingRig swinger, Action<SwingRig.Pose> apply)
    {
        var art = BodySprite.ArtScale;
        var speed = Math.Max(0.1f, PlantSpeed);
        var plot = Plot!;
        var scene = plot.Show;
        bool Live() => _planting && _tend == plan;
        SwingRig.Pose Pose(int frame, Vector2 from) => new(frame, swinger.Shoulder(frame) + from, 0f, -5f);
        var (up, down, back) = (Pose(0, ArmDown), Pose(2, new Vector2(-16, 9)), Pose(5, new Vector2(-18, 4)));
        void Over(double seconds, Action<float> step) => _tween!.TweenMethod(Callable.From<float>(f => { if (Live()) step(f); }), 0f, 1f, seconds / speed);
        void Then(Action act) => _tween!.TweenCallback(Callable.From(() => { if (Live()) act(); }));
        void Wait(double seconds) => _tween!.TweenInterval(seconds / speed);

        Bombing = "pull";
        var aim = bomb.Aim();
        // the whole stretch from here to beyond the place where it lands, and as high as she reaches
        var reach = (int)(86 * art);
        var from = Math.Min(Math.Min(aim, CentreX), plan.Foot.X);
        var to = Math.Max(Math.Max(aim, CentreX), plan.Foot.X);
        bomb.Window.Speed = speed;
        bomb.Window.Begin(new Rect2I((int)from - reach, (int)plan.Foot.Y - PullHeight, (int)(to - from) + 2 * reach, PullHeight));
        bomb.Moment("look");

        _tween = CreateTween();
        Wait(0.5);
        Over(0.3, f => apply(SwingRig.Blend(up, down, f)));
        Wait(0.15);
        for (var n = 1; n <= 2; n++)                                     // it sits tight
        {
            var hard = n;
            Over(0.2, f =>
            {
                apply(SwingRig.Blend(down, back, f));
                scene.PlantSquash = new Vector2(1 - 0.03f * hard * f, 1 + 0.06f * hard * f);
                plot.Redraw();
            });
            if (n == 2) break;
            Over(0.14, f =>
            {
                apply(SwingRig.Blend(back, down, f));
                scene.PlantSquash = Vector2.One.Lerp(new Vector2(0.97f, 1.06f), 1 - f);
                plot.Redraw();
            });
            Wait(0.15);
        }
        Then(Out);

        void Out()
        {
            scene.PlantSquash = Vector2.One;
            Bombing = "proud";
            BeginScene(new Scene("bomb flower", 30));                    // (cut short: EndPlant puts everything away)
            bomb.Moment("out");
            var lift = plan.Foot - new Vector2(0, 15 * art);
            var hands = Vector2.Zero;
            var arms = _sprite.HasAnimation("present_start") && _sprite.TryGetHold("present", out hands);
            if (!arms) hands = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - BodySprite.Headroom);
            var high = (Vector2)_win.Position + hands - new Vector2(0, (BombWindow.Radius - 4) * art);      // it rests in her hands
            var feet = new Vector2(CentreX, plan.Foot.Y);
            var size = (int)((BombWindow.Radius + 10) * art);
            _pullShown = new Rect2I((Vector2I)high - Vector2I.One * size, Vector2I.One * size * 2);
            bomb.Window.Carry(lift);
            _tending = false;                                            // she turns to the front by herself here
            Turn(right, true, () => { if (Live() && Bombing is "proud" or "panic") _sprite.Play(arms ? "present_start" : "idle"); });
            void Sway(float lean)                                        // (positive: her head goes to the left) with the bomb over it
            {
                _sprite.SetLean(lean);
                bomb.Window.Carry(feet + (high - feet).Rotated(-lean));
            }
            _tween = CreateTween();
            Over(0.55, f => bomb.Window.Carry(lift.Lerp(high, 1 - (1 - f) * (1 - f)) - new Vector2(0, 12 * art * Mathf.Sin(f * Mathf.Pi))));
            Then(() => bomb.Moment("proud"));
            Wait(2.7);
            Then(() => { bomb.Window.Light(); bomb.Moment("lit"); });
            Wait(1.3);                                                   // everybody has seen it but her
            Then(() => { Bombing = "panic"; bomb.Moment("notice"); LandSquash(0.8f); });
            Wait(0.9);
            Over(1.3, f => Sway(0.085f * Mathf.Sin(f * Mathf.Tau * 4) * Math.Min(1, 6 * (1 - f))));
            var way = Math.Sign(aim - CentreX) is var d && d != 0 ? d : 1;
            Over(0.32, f => Sway(way * 0.2f * Mathf.SmoothStep(0f, 1f, f)));
            Over(0.13, f => Sway(way * Mathf.Lerp(0.2f, -0.12f, f)));
            Then(() =>
            {
                bomb.Moment("throw");
                bomb.Window.Throw(aim);
                _pullShown = null;
                EndScene();
                Bombing = "duck";
                _bombOver = () => { if (Live()) Blown(-way); };
                if (arms) _sprite.PlayOnce("present_start", true, () => { if (Live()) _sprite.Play("idle"); }, 2.4f * speed);
                Duck(way);
            });
        }

        void Duck(int way)
        {
            _tween = CreateTween();
            Over(0.25, f => _sprite.SetLean(way * Mathf.Lerp(-0.12f, 0f, f)));
            Over(0.3, f => Crouch(way, f));
            Wait(6);                                                     // (it goes off long before that)
            Then(() => Blown(-way));
        }

        void Crouch(int way, float f)                                    // away from it, and small
        {
            _sprite.SetLean(way * 0.1f * f);
            _sprite.SetSquash(1 + 0.07f * f, 1 - 0.16f * f);
        }

        void Blown(int away)
        {
            _bombOver = null;
            _tween?.Kill();
            if (_sprite.Current != "idle") _sprite.Play("idle");
            _tween = CreateTween();
            Over(0.12, f => { _sprite.SetLean(-away * Mathf.Lerp(0.1f, 0.24f, f)); _sprite.SetSquash(1 + 0.07f * (1 - f), 1 - 0.16f * (1 - f)); });      // the wind of it
            Over(0.7, f => _sprite.SetLean(-away * 0.24f * (1 - f) * Mathf.Cos(f * 9)));
            Then(() => { Bombing = "look"; _sprite.SetLean(0f); _sprite.SetSquash(1f, 1f); });
            Wait(1.6);
            Then(() => { EndBomb(); bomb.Moment("over"); FinishPlant(plan); });
        }
    }

    /// <summary>It has gone off: she feels the wind of it and comes up again.</summary>
    public void BombOver() => _bombOver?.Invoke();

    /// <summary>Part of <see cref="EndPlant"/>: whatever cut it short.</summary>
    void EndBomb()
    {
        if (Bombing.Length == 0) return;
        if (Bombing != "pull") { _sprite.SetLean(0f); _sprite.SetSquash(1f, 1f); }
        Bombing = "";
        _bombOver = null;
    }
}
