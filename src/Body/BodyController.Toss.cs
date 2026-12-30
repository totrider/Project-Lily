using System;
using Godot;

namespace Lily.Body;

// Letting go of the pointer she stole, so that it shows: her arm goes back over her shoulder and forward, and at the top of the swing her
// hand is empty. (What flies on is the caller's business.) The arms are the pouch poses', as when she throws a find.
public partial class BodyController
{
    bool _tossing;
    /// <summary>True while she swings her arm to toss something out of her hand (until her hand is empty).</summary>
    public bool Tossing => _tossing;
    /// <summary>The room (px) she wants in front of her for a toss; with less she turns round first.</summary>
    public float TossRoom { get; set; } = 450f;

    /// <summary>
    /// She tosses away what she carries (<see cref="HandPoint"/> follows the throwing hand), ahead of her or to the side with room.
    /// <paramref name="release"/>(right) comes when it leaves her hand; then she turns to the front. A walk or run is cut short. False if
    /// she cannot now. If something interrupts her, the release never comes.
    /// </summary>
    public bool Toss(Action<bool> release)
    {
        if (!CanAct || _leapActive || _tumbleActive || _turning
            || _sprite.Rig is not { HasPouch: true } rig || !rig.HasPouchItem("bow") || !_sprite.HasAnimation("shootbody_side")) return false;
        var usable = UsableRect();
        var side = _sprite.IsSideAnimation;
        var right = FacingRight;
        if ((right ? usable.End.X - CentreX : CentreX - usable.Position.X) < TossRoom * K) right = CentreX < usable.Position.X + usable.Size.X / 2;
        var turn = !side || right != FacingRight;
        StopTween();
        _wander.Stop();
        _pouching = true;
        void Swing()
        {
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(ShootBody(right));
            rig.PouchInView = _sprite.Current == "shootbodyp_side";
            var fetch = rig.FetchKeys("bow", right, 0f);
            BowRig.PouchKey Arm(float degrees, float seconds, string ease) =>
                fetch[0] with { Near = rig.ReadyGrip(Mathf.DegToRad(degrees)), Seconds = seconds, Ease = ease, Hold = "", Sparkle = false, Dip = false, Behind = false };
            var keys = new[]
            {
                fetch[0] with { Hold = "" },
                Arm(20f, 0.16f, "out"),                                  // up in front of her: here it is
                Arm(150f, 0.26f, "inout"),                               // back over her shoulder
                Arm(50f, 0.10f, "in"),                                   // and forward: it leaves her hand here
                Arm(-30f, 0.13f, "out"),                                 // the arm follows through, empty
                fetch[0] with { Seconds = 0.3f, Ease = "inout", Hold = "" },
            };
            var let = keys[1].Seconds + keys[2].Seconds + keys[3].Seconds;
            var total = BowRig.Seconds(keys);
            _tossing = true;
            _sprite.HoldsNear = true;
            rig.BeginFetch("bow", keys, 0f);
            var show = Callable.From<float>(t => rig.ApplyFetch(keys, t));
            _tween = CreateTween();
            _tween.TweenMethod(show, 0f, let, let);
            _tween.TweenCallback(Callable.From(() =>
            {
                if (!_tossing) return;
                release(right);
                EndToss();
                LandSquash(0.4f);
            }));
            _tween.TweenMethod(show, let, total, total - let);
            _tween.Finished += () => Turn(right, true, () =>
            {
                rig.PouchMode = false;
                _pouching = false;
                UpdateAnimation();
                ScheduleWander();
            });
        }
        if (turn) { FacingRight = right; _sprite.Face(right); Turn(right, false, Swing); }
        else Swing();
        return true;
    }

    void EndToss()
    {
        _tossing = false;
        _sprite.HoldsNear = false;
    }
}
