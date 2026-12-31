using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// Tending a plant on the taskbar: she walks up to the patch, turns to it, waters it with her can, watches it grow and picks
// it. The patch itself (when it appears, how it grows and fades) is the caller's (Brain.Plants.cs) and goes on without her:
// an interruption here costs nothing, she only has to come back. Every interruption ends it at once through StopTween.
public partial class BodyController
{
    /// <summary>
    /// <see cref="Foot"/>: the middle of the patch's bottom edge (desktop px). <see cref="Ripe"/> / <see cref="There"/> are
    /// asked as she goes; <see cref="Water"/> starts the growing; <see cref="Pick"/> takes the crop and gives its picture
    /// (null = it is gone). <see cref="Ended"/> when she is through (true) or was cut short (false).
    /// </summary>
    public sealed record TendPlan(Vector2 Foot, Func<bool> Ripe, Func<bool> There, Action Water, Func<Texture2D?> Pick,
        Action? Watering = null, Action<bool>? Ended = null, PullPlan? Pull = null, BombPlan? Bomb = null);

    bool _planting;                 // all of it, the walk there too
    bool _tending;                  // at the patch: her poses are this file's
    TendPlan? _tend;

    public bool Planting => _planting || _bonk != null || _dance != null || _doze != null || _blow != null;
    /// <summary>The window the patch is shown in (null = no plants).</summary>
    public PlantWindow? Plot { get; private set; }
    /// <summary>Asked first on every pause on the ground: true if she went to see to a patch.</summary>
    public Func<bool>? PlantOnWander { get; set; }
    /// <summary>Playback speed of the tending (1 = as designed; the self-test speeds it up).</summary>
    public float PlantSpeed { get; set; } = 1f;

    public void UsePlot(PlantWindow plot) => Plot = plot;

    bool PlantOnPause() => State == BodyState.Ground && (WalkerOnWander?.Invoke() == true || MeteorOnWander?.Invoke() == true || PlantOnWander?.Invoke() == true);

    /// <summary>Tried first of all: the walking machine that is due, or here (Brain.Walker.cs).</summary>
    public Func<bool>? WalkerOnWander { get; set; }

    /// <summary>Tried on every pause on the ground, before the plants: a meteor that is due, or one that lies there (Brain.Meteor.cs).</summary>
    public Func<bool>? MeteorOnWander { get; set; }

    /// <summary>
    /// A free spot for a patch <paramref name="width"/> px wide on the taskbar of her screen: nothing on it, not in the middle of
    /// the window she keeps clear of, not under her. It stands on the taskbar's top edge, as she does.
    /// Null = none (or not known yet: it is being looked at).
    /// </summary>
    public Vector2? PlantSpot(int width, Func<float> roll)
    {
        var raw = _usableRaw();
        if (TaskbarHeight(raw) <= 0 || _sunk.ContainsKey(raw) || !TryGetTaskbarBusy(out var busy)) return null;
        var half = width / 2;
        var clear = KeepClearSpan();
        var spots = new List<int>();
        var margin = BodySprite.WindowSize.X / 2;            // room for her to stand beside it
        for (var x = raw.Position.X + margin; x <= raw.End.X - margin; x += 12)
        {
            if (Math.Abs(x - CentreX) < _win.Size.X / 2) continue;
            if (clear is { } span && x > span.From - _win.Size.X / 4 && x < span.To + _win.Size.X / 4) continue;
            var taken = false;
            foreach (var (from, to) in busy) taken |= x + half > from && x - half < to;
            if (!taken) spots.Add(x);
        }
        if (spots.Count == 0) return null;
        return new Vector2(spots[Math.Min(spots.Count - 1, (int)(roll() * spots.Count))], raw.End.Y);
    }

    /// <summary>Is a patch at <paramref name="foot"/> still in nobody's way?</summary>
    public bool PlantSpotClear(Vector2 foot, int width)
    {
        // it stands in front of the window behind it: not where the user types (while she is at it, she finishes first)
        if (!Planting && KeepClearSpan() is { } span && foot.X + width / 2f > span.From && foot.X - width / 2f < span.To) return false;
        foreach (var raw in _screensRaw())
        {
            if (foot.X < raw.Position.X || foot.X >= raw.End.X) continue;
            var h = TaskbarHeight(raw);
            if (h <= 0 || _sunk.ContainsKey(raw)) return false;
            if (TaskbarBusy?.Invoke((int)foot.X, raw.End.Y + h / 2) is not { } busy) return true;
            foreach (var (from, to) in busy)
                if (foot.X + width / 2f > from && foot.X - width / 2f < to) return false;
            return true;
        }
        return false;
    }

    const float CanTip = -0.5f;
    static readonly Vector2 ArmDown = new(-3, 17), Pouring = new(-13, 13), Picking = new(-13, 12);       // from her near shoulder, facing left

    /// <summary>She goes to the patch and sees to it. False if she cannot right now or it is out of her reach.</summary>
    public bool TendPlant(TendPlan plan)
    {
        var can = BodySprite.Part("plant_can_00.png");
        var fist = BodySprite.Part("wieldpart_fist_00.png");
        if (!IdleOnGround || _digging || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null || Plot == null
            || _sprite.Swinger is not { Loaded: true } swinger || !_sprite.HasAnimation("swingbody_side") || can == null || fist == null) return false;

        var usable = UsableRect();
        if (plan.Foot.X < usable.Position.X || plan.Foot.X >= usable.End.X) return false;          // the patch is on another screen
        var art = BodySprite.ArtScale;
        var wide = BodySprite.WindowSize.X;
        var standing = swinger.Shoulder(0);
        // where in her window the water lands when she faces left: that goes over the middle of the patch
        var spout = PlantWindow.Spout(BodySprite.FrameToWindow(standing + Pouring), CanTip, false);
        var offset = spout.X - 8 * art;
        int XFor(bool right) => (int)(plan.Foot.X - (right ? wide - offset : offset));
        bool Fits(int x) => x >= usable.Position.X && x + _win.Size.X <= usable.End.X;
        var leftward = XFor(false);
        var rightward = XFor(true);
        if (!Fits(leftward) && !Fits(rightward)) return false;
        var right = !Fits(leftward) || Fits(rightward) && Math.Abs(rightward - _win.Position.X) < Math.Abs(leftward - _win.Position.X);
        var target = right ? rightward : leftward;

        StopTween();
        _wander.Stop();
        _planting = true;
        _tend = plan;
        var speed = Math.Max(0.1f, PlantSpeed);
        var plot = Plot;
        var scene = plot.Show;
        bool Live() => _planting && _tend == plan;

        Vector2 OnDesk(Vector2 inWindow) => (Vector2)_win.Position + new Vector2(right ? wide - inWindow.X : inWindow.X, inWindow.Y);
        SwingRig.Pose Pose(int frame, Vector2 from) => new(frame, swinger.Shoulder(frame) + from, 0f, -5f);
        void Apply(SwingRig.Pose pose)
        {
            _sprite.ShowSwing(pose);
            scene.Hand = OnDesk(BodySprite.FrameToWindow(swinger.Hand));
        }

        void Arrive(int waits)
        {
            if (!Live() || State != BodyState.Ground) return;
            _wander.Stop();                            // (the walk set her roaming timer going again)
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => Arrive(waits - 1); return; }
            _win.Position = new Vector2I(target, _win.Position.Y);
            Turn(right, false, Begin);
        }

        void Begin()
        {
            if (!Live()) return;
            if (!plan.There()) { Leave(); return; }
            _tending = true;
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(SwingBody(right));
            swinger.HoldNothing();
            scene.Mirrored = right;
            Apply(Pose(0, ArmDown));
            if (plan.Ripe()) Harvest(); else Water();
        }

        void Water()
        {
            (scene.Can, scene.Fist, scene.CanTilt, scene.CanScale) = (can, fist, 0f, 0.3f);
            plan.Watering?.Invoke();
            _tween = CreateTween();
            // out of her pouch, growing as it comes, then tipped
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                Apply(Pose(0, ArmDown.Lerp(Pouring, f)));
                scene.CanScale = 0.3f + 0.7f * f;
                plot.Redraw();
            }), 0f, 1f, 0.4 / speed);
            _tween.TweenMethod(Callable.From<float>(f => { if (Live()) { scene.CanTilt = CanTip * f; plot.Redraw(); } }), 0f, 1f, 0.25 / speed);
            _tween.TweenCallback(Callable.From(plan.Water));
            _tween.TweenMethod(Callable.From<float>(t => { if (Live()) { scene.Pour = t; plot.Redraw(); } }), 0f, 2.2f, 2.2 / speed);
            _tween.TweenCallback(Callable.From(() => { scene.Pour = -1f; plot.Redraw(); }));
            _tween.TweenMethod(Callable.From<float>(f => { if (Live()) { scene.CanTilt = CanTip * (1 - f); plot.Redraw(); } }), 0f, 1f, 0.2 / speed);
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                Apply(Pose(0, Pouring.Lerp(ArmDown, f)));
                scene.CanScale = 1f - 0.7f * f;
                plot.Redraw();
            }), 0f, 1f, 0.35 / speed);
            _tween.TweenCallback(Callable.From(() => { (scene.Can, scene.Fist) = (null, null); plot.Redraw(); Watch(); }));
        }

        void Watch()                                   // until it is ripe
        {
            if (!Live()) return;
            if (!plan.There()) { Leave(); return; }
            if (plan.Ripe()) { Harvest(); return; }
            _tween = CreateTween();
            _tween.TweenInterval(0.25);
            _tween.TweenCallback(Callable.From(Watch));
        }

        void Harvest()
        {
            if (plan.Bomb is { } bomb) { PickBomb(plan, bomb, right, swinger, Apply); return; }
            if (plan.Pull is { } pull) { Uproot(plan, pull, right, swinger, Apply); return; }
            var up = Pose(0, ArmDown);
            var down = Pose(2, Picking);
            var pocket = OnDesk(BodySprite.FrameToWindow(standing + new Vector2(0, 26)));
            var from = plan.Foot - new Vector2(0, 10 * art);
            _tween = CreateTween();
            _tween.TweenInterval(0.6 / speed);
            _tween.TweenMethod(Callable.From<float>(f => { if (Live()) Apply(SwingRig.Blend(up, down, f)); }), 0f, 1f, 0.3 / speed);
            _tween.TweenCallback(Callable.From(() =>
            {
                if (!Live()) return;
                if (plan.Pick() is not { } crop) { Leave(); return; }
                var hand = scene.Hand - new Vector2(0, crop.GetHeight() * art / 2f - 2 * art);
                (scene.Crop, scene.CropAt, scene.CropScale) = (crop, from, 1f);
                _tween = CreateTween();
                _tween.TweenMethod(Callable.From<float>(f =>
                {
                    if (!Live()) return;
                    scene.CropAt = from.Lerp(hand, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 24f * art);
                    plot.Redraw();
                }), 0f, 1f, 0.4 / speed);
                _tween.TweenInterval(1.4 / speed);
                _tween.TweenMethod(Callable.From<float>(f =>
                {
                    if (!Live()) return;
                    scene.CropAt = hand.Lerp(pocket, f);
                    scene.CropScale = 1f - 0.7f * f;
                    plot.Redraw();
                }), 0f, 1f, 0.35 / speed);
                _tween.TweenCallback(Callable.From(() => { scene.Crop = null; plot.Redraw(); Leave(); }));
            }));
        }

        void Leave()
        {
            if (!Live()) return;
            plot.EmptyHands();
            if (!_tending) { FinishPlant(plan); return; }
            _tending = false;
            Turn(right, true, () => FinishPlant(plan));
        }

        if (Math.Abs(_win.Position.X - target) < 8) Arrive(0);
        else
        {
            WalkWithTurn(target > _win.Position.X, _win.Position.X, target, usable.Position.X, usable.End.X - _win.Size.X, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Arrive(20));
        }
        return true;
    }

    void FinishPlant(TendPlan plan)
    {
        if (!_planting || _tend != plan) return;
        _planting = false;
        _tending = false;
        _tend = null;
        UpdateAnimation();
        ScheduleWander();
        plan.Ended?.Invoke(true);
    }

    void EndPlant()
    {
        if (!_planting) return;
        _planting = false;
        _tending = false;
        var plan = _tend;
        _tend = null;
        Plot?.EmptyHands();
        plan?.Ended?.Invoke(false);
        EndSwallow(false);
        EndPull();
        EndBomb();
        EndChop();
        EndGather();
        EndLead();
        EndMeteor();
        EndPeer(false);
        EndBrood(false);
        CutVisit();
        EndClimb(false);
        EndBonk(false);
        EndDance(false);
        EndDoze(false);
        EndBlow(false);
    }
}
