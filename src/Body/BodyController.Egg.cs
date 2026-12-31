using System;
using Godot;

namespace Lily.Body;

// The leathery egg (Brain.Egg.cs): she goes up to it, and from the moment it opens she stands, leans and steps as the scene has it
// (EggTape), bent over backwards under the leap and down to the creature afterwards. It counts as tending a plant (Planting), not as a
// scene: picked up in the middle, the rest goes on without her.
public partial class BodyController
{
    const float PeerBeside = 100;                 // her middle from the egg's, art px: where the scene begins

    /// <summary><see cref="Side"/>: which side of it she stands on (-1 = left). <see cref="Ready"/>: she is there and looks at it.</summary>
    public sealed record PeerPlan(Vector2 Foot, int Side, Func<bool> There, Action Ready, Action<bool> Ended, float Beside = PeerBeside);

    PeerPlan? _peer;

    /// <summary>"walk", "look" (she stands before it), "scene" (it is open); "" = she is not at it.</summary>
    public string Peering { get; private set; } = "";

    /// <summary>Off she goes to look at it. False if she cannot right now, or it is not on her screen.</summary>
    public bool PeerAt(PeerPlan plan)
    {
        var usable = UsableRect();
        var wide = _win.Size.X;
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null
            || plan.Foot.X < usable.Position.X || plan.Foot.X >= usable.End.X) return false;
        var most = Math.Max(usable.Position.X, usable.End.X - wide);
        var home = Math.Clamp((int)(plan.Foot.X + plan.Side * plan.Beside * BodySprite.ArtScale - wide / 2f), usable.Position.X, most);
        StopTween();
        _wander.Stop();
        _planting = true;
        _peer = plan;
        Peering = "walk";

        void Arrive(int waits)
        {
            if (_peer != plan || State != BodyState.Ground) return;
            _wander.Stop();
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => Arrive(waits - 1); return; }
            if (!plan.There()) { PeerOver(false); return; }                // (it was opened before she got there)
            _win.Position = new Vector2I(home, GroundY());
            _tending = true;                                               // (UpdateAnimation leaves her poses alone from here)
            Peering = "look";
            PeerPose("to", 0);
            GetTree().CreateTimer(0.8 / Math.Max(0.1f, PlantSpeed)).Timeout += () =>
            {
                if (_peer != plan || Peering != "look") return;
                if (!plan.There()) { PeerOver(false); return; }
                Peering = "scene";
                plan.Ready();
            };
        }

        if (Math.Abs(_win.Position.X - home) < 8) Arrive(0);
        else
            WalkWithTurn(home > _win.Position.X, _win.Position.X, home, usable.Position.X, most, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Arrive(20));
        return true;
    }

    void PeerPose(string pose, int frame)
    {
        if (_peer is not { } plan) return;
        if (pose == "front") { _sprite.Play("idle"); return; }
        FacingRight = pose == "to" == plan.Side < 0;
        _sprite.Face(FacingRight);
        _sprite.HoldFrame(FacingRight ? "walkp_side" : "walk_side", frame);
    }

    /// <summary>This moment of the scene, on the way to the next.</summary>
    public void PeerStep(EggTape.Her now, EggTape.Her next, float part)
    {
        if (_peer is not { } plan || Peering != "scene" || State != BodyState.Ground) return;
        var way = plan.Side < 0 ? 1 : -1;
        var usable = UsableRect();
        PeerPose(now.Pose, now.Frame);
        _sprite.SetLean(way * Mathf.DegToRad(Mathf.Lerp(now.Lean, next.Pose == now.Pose ? next.Lean : now.Lean, part)));
        var x = plan.Foot.X + way * Mathf.Lerp(now.X, next.X, part) * BodySprite.ArtScale - _win.Size.X / 2f;
        var at = new Vector2I(Math.Clamp(Mathf.RoundToInt(x), usable.Position.X, Math.Max(usable.Position.X, usable.End.X - _win.Size.X)), GroundY());
        if (at != _win.Position) _win.Position = at;
    }

    /// <summary>Not a scene off the tape but one thing at a time: she looks at it ("to"), away from it or to the front, and leans that far toward it (degrees) within so many seconds.</summary>
    public void PeerLook(string pose, float lean, double seconds)
    {
        if (_peer is not { } plan || Peering != "scene" || State != BodyState.Ground) return;
        PeerPose(pose, 0);
        var (from, to) = (_sprite.Lean, (plan.Side < 0 ? 1 : -1) * Mathf.DegToRad(lean));
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f => { if (_peer == plan) _sprite.SetLean(Mathf.Lerp(from, to, f)); }), 0f, 1f, seconds / Math.Max(0.1f, PlantSpeed));
    }

    /// <summary>It is over, or was called off: she is free again.</summary>
    public void PeerOver(bool done)
    {
        if (_peer == null) return;
        _planting = false;
        EndPeer(done);
        UpdateAnimation();
        ScheduleWander();
    }

    /// <summary>Part of <see cref="EndPlant"/>: whatever cut it short.</summary>
    void EndPeer(bool done)
    {
        if (_peer is not { } plan) return;
        if (Peering != "walk") _sprite.SetLean(0f);
        _peer = null;
        Peering = "";
        _tending = false;
        plan.Ended(done);
    }
}
