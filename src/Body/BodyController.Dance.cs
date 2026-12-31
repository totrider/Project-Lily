using System;
using Godot;

namespace Lily.Body;

// She dances with the dancing flower (Brain.Groove.cs runs it), or plays for it on an instrument she forged. No scene: she can be picked up
// at any time, the flower waits, and the verses she has danced count.
public partial class BodyController
{
    /// <summary>
    /// <see cref="Foot"/> = the middle of the flower's bottom edge, <see cref="There"/> = it still waits. <see cref="Verses"/> = how many are left.
    /// <see cref="Moment"/>: "start", "verse" (one is danced), "bow" (the last one was). <see cref="Play"/> = she plays this instead of dancing (its
    /// swings are the verses). <see cref="Ended"/>(false) = cut short.
    /// </summary>
    public sealed record DancePlan(Vector2 Foot, Func<bool> There, int Verses, Action<string> Moment, WieldPlan? Play, Action<bool> Ended);

    DancePlan? _dance;

    /// <summary>What she is doing at the flower: "", "walk", "dance", "play" or "bow".</summary>
    public string Dancing { get; private set; } = "";
    /// <summary>Which picture of the dance she is at (0..7, and 8..15 with both arms up); -1 = none. The flower keeps time by it.</summary>
    public int DanceStep => Dancing == "dance" && _sprite.PlayingRaw is "dance" or "danceup" ? _sprite.StepNow + (_sprite.PlayingRaw == "danceup" ? 8 : 0) : -1;

    const float DanceBeside = 62;             // art px from the flower's middle to hers
    const float VerseSeconds = 3.2f;          // four rounds of the dance

    /// <summary>Off she goes. False if she cannot right now.</summary>
    public bool DanceBy(DancePlan plan)
    {
        var usable = UsableRect();
        var art = BodySprite.ArtScale;
        var wide = BodySprite.WindowSize.X;
        if (!IdleOnGround || _chaseActive || _leapActive || _tumbleActive || _walking || _turning || _sit != null || !_sprite.HasAnimation("dance")
            || plan.Foot.X < usable.Position.X || plan.Foot.X >= usable.End.X) return false;
        float Beside(int side) => plan.Foot.X + side * DanceBeside * art - wide / 2f;
        var from = CentreX < plan.Foot.X ? -1 : 1;
        if (!RoomToStand(plan.Foot, Beside(from))) from = -from;
        var most = Math.Max(usable.Position.X, usable.End.X - wide);
        var home = Math.Clamp((int)Beside(from), usable.Position.X, most);

        StopTween();
        _wander.Stop();
        _planting = true;
        _dance = plan;
        Dancing = "walk";
        var speed = Math.Max(0.1f, PlantSpeed);
        bool Live() => _dance == plan;
        void Then(Action what) => _tween!.TweenCallback(Callable.From(() => { if (Live()) what(); }));

        void Arrive(int waits)
        {
            if (!Live() || State != BodyState.Ground) return;
            _wander.Stop();
            if (_turning && waits > 0) { GetTree().CreateTimer(0.1).Timeout += () => Arrive(waits - 1); return; }
            if (!plan.There()) { GiveUp(); return; }
            _win.Position = new Vector2I(home, GroundY());
            if (plan.Play is { } play) { Strike(play); return; }
            _tending = true;                                              // (UpdateAnimation leaves her poses alone from here)
            Dancing = "dance";
            plan.Moment("start");
            Verse(0);
        }

        void Verse(int n)
        {
            if (!Live()) return;
            if (!plan.There()) { GiveUp(); return; }
            var up = n % 2 == 1;
            _sprite.SetPlaybackScale(speed);
            _sprite.Play(up ? "danceup" : "dance");
            _tween = CreateTween();
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (!Live()) return;
                var step = Mathf.Sin(f * 4 * Mathf.Tau) * 3 * art * (up ? 1 : -1);          // from foot to foot, with her hips
                _win.Position = new Vector2I(Math.Clamp(home + Mathf.RoundToInt(step), usable.Position.X, most), GroundY());
            }), 0f, 1f, VerseSeconds / speed);
            _tween.TweenMethod(Callable.From<float>(f =>
            {
                if (Live()) _win.Position = new Vector2I(home, GroundY() - Mathf.RoundToInt(11 * art * Mathf.Sin(f * Mathf.Pi)));
            }), 0f, 1f, 0.3f / speed);
            Then(() =>
            {
                LandSquash(0.6f);
                plan.Moment("verse");
                if (Live() && n + 1 >= plan.Verses) Bow();
            });
            if (n + 1 >= plan.Verses) return;
            _tween.TweenInterval(0.15 / speed);
            Then(() => Verse(n + 1));
        }

        void Bow()
        {
            Dancing = "bow";
            _sprite.SetPlaybackScale(1f);
            _sprite.Play("idle");
            plan.Moment("bow");
            _tween = CreateTween();
            _tween.TweenInterval(1.6 / speed);
            Then(() =>
            {
                EndDance(true);
                UpdateAnimation();
                ScheduleWander();
            });
        }

        void Strike(WieldPlan play)
        {
            _planting = false;                                            // (from here it is the instrument's doing; Wield asks for idle hands)
            if (!Wield(play with { Toward = () => (Vector2I)plan.Foot, Ended = done => { play.Ended?.Invoke(done); if (Live()) EndDance(done); } })) { GiveUp(); return; }
            Dancing = "play";
            plan.Moment("start");
        }

        void GiveUp()
        {
            StopTween();
            EndDance(false);
            UpdateAnimation();
            ScheduleWander();
        }

        if (Math.Abs(_win.Position.X - home) < 8) Arrive(0);
        else
            WalkWithTurn(home > _win.Position.X, _win.Position.X, home, usable.Position.X, most, x =>
            {
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => Arrive(20));
        return true;
    }

    void EndDance(bool done)
    {
        if (_dance is not { } plan) return;
        if (Dancing is "dance" or "bow") _sprite.SetPlaybackScale(1f);
        (_dance, _planting, _tending) = (null, false, false);
        Dancing = "";
        plan.Ended(done);
    }
}
