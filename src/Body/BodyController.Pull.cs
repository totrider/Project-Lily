using System;
using Godot;

namespace Lily.Body;

// The mandrake comes out of the ground (part of TendPlant, BodyController.Plant.cs; what it means is Brain.Mandrake.cs). It opens its
// eyes, she tugs three times, out it comes and over her head, and there it screams until it has screamed itself to sleep. Its small
// root goes into her pouch and she is dizzy: she sways on her feet. In earmuffs she hears nothing of it. From the moment it is out until
// the root is put away it is a scene: her hands are full.
public partial class BodyController
{
    /// <summary><see cref="Muffled"/>: she cannot hear it. <see cref="Moment"/>: "wake", "out", "scream", "hush", "kept", "dizzy", "over" as they come.
    /// <see cref="Root"/>: the small root she keeps.</summary>
    public sealed record PullPlan(Func<bool> Muffled, Action<string> Moment, Texture2D Root);

    /// <summary>What is over her head, for her speech bubble.</summary>
    Rect2I? _pullShown;

    /// <summary>It is out of the ground and not yet in her pouch.</summary>
    public bool HoldingRoot { get; private set; }
    /// <summary>She sways from the scream.</summary>
    public bool Reeling { get; private set; }
    /// <summary>How long it screams (s).</summary>
    public const double ScreamSeconds = 3.8;

    /// <summary>All of the mandrake's pictures are there (0-2 screaming, 3 asleep, 4 awake in the ground, 5 alarmed).</summary>
    public static bool HasMandrake
    {
        get
        {
            for (var i = 0; i < 6; i++) if (BodySprite.Part($"mandrake_{i:00}.png") == null) return false;
            return true;
        }
    }

    /// <summary>Height of what it needs above the ground (px): she, the root over her head and its noise.</summary>
    public static int PullHeight => Mathf.CeilToInt(236 * BodySprite.ArtScale);

    void Uproot(TendPlan plan, PullPlan pull, bool right, SwingRig swinger, Action<SwingRig.Pose> apply)
    {
        var art = BodySprite.ArtScale;
        var speed = Math.Max(0.1f, PlantSpeed);
        var plot = Plot!;
        var scene = plot.Show;
        bool Live() => _planting && _tend == plan;
        Texture2D Picture(int n) => BodySprite.Part($"mandrake_{n:00}.png")!;
        SwingRig.Pose Pose(int frame, Vector2 from) => new(frame, swinger.Shoulder(frame) + from, 0f, -5f);
        var (up, down, back) = (Pose(0, ArmDown), Pose(2, new Vector2(-16, 9)), Pose(5, new Vector2(-18, 4)));
        void Over(double seconds, Action<float> step) => _tween!.TweenMethod(Callable.From<float>(f => { if (Live()) { step(f); plot.Redraw(); } }), 0f, 1f, seconds / speed);
        void Then(Action act) => _tween!.TweenCallback(Callable.From(() => { if (Live()) act(); }));
        void Wait(double seconds) => _tween!.TweenInterval(seconds / speed);

        _tween = CreateTween();
        Wait(0.4);
        Then(() => { scene.Plant = Picture(4); plot.Redraw(); pull.Moment("wake"); });
        Wait(1.1);
        Over(0.3, f => apply(SwingRig.Blend(up, down, f)));
        for (var n = 1; n <= 3; n++)
        {
            var hard = n;
            Then(() => { scene.Plant = Picture(hard == 1 ? 4 : 5); plot.Redraw(); });
            Over(0.22, f =>
            {
                apply(SwingRig.Blend(down, back, f));
                scene.PlantSquash = new Vector2(1 - 0.03f * hard * f, 1 + 0.07f * hard * f);
            });
            Wait(0.12 * n);
            if (n == 3) break;
            Over(0.12, f =>
            {
                apply(SwingRig.Blend(back, down, f));
                scene.PlantSquash = new Vector2(1 + 0.03f * hard * (1 - f), 1 - 0.05f * hard * (1 - f));
            });
            Wait(0.2);
        }
        Then(Out);

        void Out()
        {
            scene.PlantSquash = Vector2.One;
            var half = Picture(0).GetHeight() / 2f;
            var from = plan.Foot - new Vector2(0, 20 * art);
            HoldingRoot = true;
            BeginScene(new Scene("mandrake", 40));                       // (cut short: EndPlant puts everything away)
            pull.Moment("out");
            (scene.Crop, scene.CropAt, scene.CropScale) = (Picture(2), from, 1f);
            var hands = Vector2.Zero;
            var arms = _sprite.HasAnimation("present_start") && _sprite.TryGetHold("present", out hands);
            if (!arms) hands = new Vector2(BodySprite.WindowSize.X / 2f, BodySprite.FeetY - BodySprite.Headroom);
            var to = (Vector2)_win.Position + hands + new Vector2(0, 6 * art - (half - 6) * art);      // its feet are in her hands (6 empty rows under them)
            _pullShown = new Rect2I((Vector2I)(to - new Vector2(42, half) * art), new Vector2I((int)(84 * art), (int)((2 * half - 6) * art)));
            _tending = false;                                            // she turns to the front by herself here
            Turn(right, true, () => { if (Live()) _sprite.Play(arms ? "present_start" : "idle"); });
            _tween = CreateTween();
            Over(0.55, f => scene.CropAt = from.Lerp(to, 1 - (1 - f) * (1 - f)) - new Vector2(0, 14 * art * Mathf.Sin(f * Mathf.Pi)));
            Then(() => pull.Moment("scream"));
            Over(ScreamSeconds, f =>
            {
                var t = f * (float)ScreamSeconds;
                var breath = t % 2f > 1.65f;                             // it has to breathe too
                scene.Crop = Picture(breath ? 2 : (int)(t * 9) % 2);
                scene.CropAt = to + (breath ? Vector2.Zero : new Vector2((int)(t * 23) % 3 - 1, (int)(t * 17) % 2) * art);
                (scene.Cry, scene.CryAt) = (breath ? -1 : t, to + new Vector2(0, 10 * art));
            });
            Then(() => { (scene.Crop, scene.CropAt, scene.Cry) = (Picture(3), to, -1); plot.Redraw(); pull.Moment("hush"); });
            Wait(1.8);
            var small = to + new Vector2(0, (half - 6) * art - pull.Root.GetHeight() * art / 2f - 2 * art);
            Over(0.35, f => { scene.CropAt = to.Lerp(small, f); scene.CropScale = 1 - 0.72f * f; });
            Then(() =>
            {
                (scene.Crop, scene.CropScale, scene.CropAt) = (pull.Root, 1, small);
                _pullShown = new Rect2I((Vector2I)(small - pull.Root.GetSize() * art / 2f), (Vector2I)(pull.Root.GetSize() * art));
                plot.Redraw();
                pull.Moment("kept");
            });
            Over(0.25, f => scene.CropScale = 1 + 0.35f * Mathf.Sin(f * Mathf.Pi));
            Wait(1.8);
            Then(() => { if (arms) _sprite.PlayOnce("present_start", true, () => { if (Live()) _sprite.Play("idle"); }, speed); });
            var pocket = (Vector2)_win.Position + new Vector2(BodySprite.WindowSize.X / 2f - 12 * art, BodySprite.FeetY - 36 * art);      // her pouch
            Over(0.4, f => { scene.CropAt = small.Lerp(pocket, f); scene.CropScale = 1 - 0.75f * f; });
            Then(() =>
            {
                scene.Crop = null;
                plot.Redraw();
                (HoldingRoot, _pullShown) = (false, null);
                EndScene();
                if (pull.Muffled()) { pull.Moment("over"); FinishPlant(plan); return; }
                _sprite.Play("idle");
                pull.Moment("dizzy");
                Reel();
            });
        }

        void Reel()
        {
            Reeling = true;
            const float seconds = 5f;
            _tween = CreateTween();
            Over(seconds, f => _sprite.SetLean(0.24f * Mathf.Sin(f * seconds * 2.7f) * Math.Min(1, f * 6) * (1 - f * f)));
            Then(() => { StopReeling(); pull.Moment("over"); FinishPlant(plan); });
        }
    }

    void StopReeling()
    {
        if (!Reeling) return;
        Reeling = false;
        _sprite.SetLean(0f);
    }

    /// <summary>Part of <see cref="EndPlant"/>: whatever cut it short.</summary>
    void EndPull()
    {
        (HoldingRoot, _pullShown) = (false, null);
        StopReeling();
    }
}
