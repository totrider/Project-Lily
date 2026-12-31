using System;
using Godot;

namespace Lily.Body;

// The walking machine is here (Brain.Walker.cs, WalkerWindow): she does what the visit asks of her, one thing at a time, and stands still in
// between. It counts as tending a plant (Planting), not as a scene: picked up or called away, the visit is told (Lost) and waits for her.
public partial class BodyController
{
    sealed class Visit { public Action Lost = null!; }

    Visit? _visit;
    Vector2 _visitHand;                          // where her near hand is, from the shoulder (frame px, facing left)
    static readonly Vector2 HandDown = new(-3f, 21f);

    /// <summary>She is with the machine.</summary>
    public bool Visiting => _visit != null;
    /// <summary>What she is doing there: "stand", "walk", "side" (seen from the side, her hand free), "turn"; "" = no visit.</summary>
    public string VisitDoing { get; private set; } = "";
    /// <summary>Where her near hand is (desktop px) while she stands sideways.</summary>
    public Vector2 VisitHandAt => VisitDoing == "side" ? FromFrame(_sprite.Swinger!.Hand) : Vector2.Zero;

    /// <summary>From here on she is the visit's, until <see cref="EndVisit"/>. False if she cannot right now.</summary>
    public bool BeginVisit(Action lost)
    {
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null || _planting
            || _sprite.Swinger is not { Loaded: true } || !_sprite.HasAnimation("swingbody_side")) return false;
        StopTween();
        _wander.Stop();
        _planting = true;
        _visit = new Visit { Lost = lost };
        VisitDoing = "stand";
        return true;
    }

    /// <summary>It is over: she is her own again.</summary>
    public void EndVisit()
    {
        if (_visit == null) return;
        LeaveVisit();
        _planting = false;
        UpdateAnimation();
        ScheduleWander();
    }

    void LeaveVisit()
    {
        _visit = null;
        VisitDoing = "";
        if (Catching.Length > 0)
        {
            Catching = "";
            FindLift = 0;
            _sprite.HideFind();
        }
        _tending = false;
    }

    /// <summary>Part of <see cref="EndPlant"/>: whatever cut it short.</summary>
    void CutVisit()
    {
        if (_visit is not { } visit) return;
        LeaveVisit();
        visit.Lost();
    }

    /// <summary>To a place on her screen (her middle, desktop px). <paramref name="side"/>: she stays sideways, her hand free.</summary>
    public void VisitWalk(float centreX, float speed, bool side, Action done)
    {
        if (_visit is not { } visit) return;
        var usable = UsableRect();
        var target = Math.Clamp((int)(centreX - _win.Size.X / 2f), usable.Position.X, Math.Max(usable.Position.X, usable.End.X - _win.Size.X));
        var from = _win.Position.X;
        var right = target > from;
        if (Math.Abs(target - from) < 4) { if (side) VisitSide(FacingRight, done); else VisitFront(done); return; }
        _tending = false;
        VisitDoing = "walk";
        FacingRight = right;
        WalkWithTurn(right, from, target, Math.Min(from, target), Math.Max(from, target), x =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
        }, () => Arrive(20), endInSide: side, speed: speed);

        void Arrive(int turns)
        {
            _wander.Stop();
            if (_visit != visit || State != BodyState.Ground) return;
            if (!side && _turning && turns > 0) { GetTree().CreateTimer(0.05).Timeout += () => Arrive(turns - 1); return; }
            _walking = false;
            _sprite.SetPlaybackScale(1f);
            _win.Position = new Vector2I(target, GroundY());
            if (side) { StandSide(right); done(); return; }
            VisitDoing = "stand";
            UpdateAnimation();
            done();
        }
    }

    /// <summary>About how long a run so far takes her (desktop px, seconds).</summary>
    public double VisitSeconds(float far, float speed)
    {
        var turn = _sprite.HasAnimation("turn_r") ? _sprite.AnimationSeconds("turn_r") / Math.Max(TurnSpeed, 0.01f) : 0.0;
        return turn + far / (_sprite.SpeedOf(WalkAnimationFor(true), WalkSpeed) * speed * Math.Clamp(Pace?.Invoke() ?? 1f, 0.5f, 2f));
    }

    void StandSide(bool right)
    {
        VisitDoing = "side";
        _tending = true;                          // (UpdateAnimation leaves her poses alone from here)
        FacingRight = right;
        _sprite.Face(right);
        _sprite.Play(SwingBody(right));
        _sprite.Swinger!.HoldNothing();
        ShowHand(HandDown);
    }

    /// <summary>Round to one side, her near hand free.</summary>
    public void VisitSide(bool right, Action done)
    {
        if (_visit is not { } visit) return;
        if (VisitDoing == "side" && FacingRight == right) { done(); return; }
        _tending = false;
        VisitDoing = "turn";
        FacingRight = right;
        _sprite.Face(right);
        Turn(right, false, () => { if (_visit == visit) { StandSide(right); done(); } });
    }

    /// <summary>Back to the front.</summary>
    public void VisitFront(Action done)
    {
        if (_visit is not { } visit) return;
        void Stand()
        {
            _tending = false;
            VisitDoing = "stand";
            UpdateAnimation();
            done();
        }
        if (VisitDoing != "side") { Stand(); return; }
        VisitDoing = "turn";
        Turn(FacingRight, true, () => { if (_visit == visit) Stand(); });
    }

    void ShowHand(Vector2 fromShoulder)
    {
        _visitHand = fromShoulder;
        _sprite.ShowSwing(new SwingRig.Pose(0, _sprite.Swinger!.Shoulder(0) + fromShoulder, 0f, 0f, true));
    }

    Vector2 FromFrame(Vector2 frame)
    {
        var at = BodySprite.FrameToWindow(frame);
        return _win.Position + new Vector2(FacingRight ? BodySprite.WindowSize.X - at.X : at.X, at.Y);
    }

    /// <summary>A place on the desktop as her hand sees it: from her shoulder, in frame px.</summary>
    Vector2 FromShoulder(Vector2 desktop)
    {
        var at = desktop - _win.Position;
        if (FacingRight) at.X = BodySprite.WindowSize.X - at.X;
        var zero = BodySprite.FrameToWindow(Vector2.Zero);
        return (at - zero) / (BodySprite.FrameToWindow(Vector2.One) - zero) - _sprite.Swinger!.Shoulder(0);
    }

    /// <summary>Her hand goes to a place on the desktop; <paramref name="part"/> = only so much of the way from where it hangs.</summary>
    public void VisitReach(Vector2 to, float part, double seconds, Action done) => MoveHand(HandDown.Lerp(FromShoulder(to), part), seconds, done);

    public void VisitHandDown(double seconds, Action done) => MoveHand(HandDown, seconds, done);

    void MoveHand(Vector2 to, double seconds, Action done)
    {
        if (_visit is not { } visit || VisitDoing != "side") return;
        var from = _visitHand;
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f =>
        {
            if (_visit == visit && VisitDoing == "side") ShowHand(from.Lerp(to, Mathf.SmoothStep(0f, 1f, f)) - new Vector2(0, 3 * Mathf.Sin(f * Mathf.Pi)));
        }), 0f, 1f, seconds / Math.Max(0.1f, PlantSpeed));
        _tween.TweenCallback(Callable.From(() => { if (_visit == visit && VisitDoing == "side") done(); }));
    }

    /// <summary>She waves, seen from the side.</summary>
    public void VisitWave(double seconds, Action done)
    {
        if (_visit is not { } visit || VisitDoing != "side") return;
        var from = _visitHand;
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t =>
        {
            if (_visit != visit || VisitDoing != "side") return;
            var k = Mathf.SmoothStep(0f, 1f, Math.Min(1f, t / 0.3f)) * Mathf.SmoothStep(0f, 1f, Math.Min(1f, ((float)seconds - t) / 0.3f));
            ShowHand(from.Lerp(new Vector2(-16 - 4 * Mathf.Sin(t * 15), -13), k));
        }), 0f, (float)seconds, seconds / Math.Max(0.1f, PlantSpeed));
        _tween.TweenCallback(Callable.From(() => { if (_visit == visit && VisitDoing == "side") done(); }));
    }

    /// <summary>A little hop on the spot (she keeps time with its dance).</summary>
    public void VisitHop(float high = 7)
    {
        if (_visit is not { } visit || VisitDoing != "stand") return;
        var ground = GroundY();
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f =>
        {
            if (_visit == visit && State == BodyState.Ground) _win.Position = new Vector2I(_win.Position.X, ground - (int)(high * BodySprite.ArtScale * 4 * f * (1 - f)));
        }), 0f, 1f, 0.26 / Math.Max(0.1f, PlantSpeed));
        _tween.TweenCallback(Callable.From(() => { if (_visit == visit && State == BodyState.Ground) { _win.Position = new Vector2I(_win.Position.X, ground); LandSquash(0.35f); } }));
    }
}
