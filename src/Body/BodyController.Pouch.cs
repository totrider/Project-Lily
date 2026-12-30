using System;
using Godot;

namespace Lily.Body;

// Her hip pouch: the things she uses (the bow, the claw line) come out of it and go back in, instead of appearing in her hands.
// The poses are data played by the arm rig (BowRig.Pouch.cs; art script Art/Pipeline/lily_pouch.py): this file is the timing and
// the order of things. Taking out: she turns from the front to the side, reaches into the pouch and pulls the item out, ending in
// the pose she uses it from. Putting back: the same backwards, a pat on the pouch if it is in view, and the turn back to the front
// is the caller's. Every interruption (a grab, a fall, hiding her) ends it at once through StopTween.
public partial class BodyController
{
    bool _pouching;

    /// <summary>True while she is taking something out of her pouch or putting it back.</summary>
    public bool Pouching => _pouching;

    /// <summary>After a trip by the claw line she puts the device back in her pouch (the self-test's older checks switch it off).</summary>
    public bool StowAfterHook { get; set; } = true;

    /// <summary>
    /// She turns to the side (if she is not there yet), takes <paramref name="item"/> out of her pouch and ends holding it out along
    /// <paramref name="aim"/> (radians, asked once she stands in the side view); then <paramref name="then"/>, which takes the rig over
    /// (it still shows the last pouch pose: set <see cref="BowRig.PouchMode"/> false and pose the rig). Without pouch art
    /// <paramref name="then"/> is called at once.
    /// </summary>
    void TakeOut(string item, bool right, Func<float> aim, float speed, Action then)
    {
        if (_sprite.Rig is not { HasPouch: true } rig || !rig.HasPouchItem(item) || !_sprite.HasAnimation("shootbody_side")) { then(); return; }
        if (!_hookActive) TakeClaw();
        _pouching = true;
        void Fetch()
        {
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(ShootBody(right));
            rig.PouchInView = _sprite.Current == "shootbodyp_side";
            var keys = rig.FetchKeys(item, right, aim());
            var total = BowRig.Seconds(keys);
            rig.BeginFetch(item, keys, 0f);
            _tween = CreateTween();
            _tween.TweenMethod(Callable.From<float>(t => rig.ApplyFetch(keys, t)), 0f, total, total / Math.Max(0.1f, speed));
            _tween.Finished += () => { _pouching = false; then(); };
        }
        if (_sprite.Current.StartsWith("shootbody") && _sprite.FacingRight == right) Fetch();
        else Turn(right, false, Fetch);
    }

    /// <summary>
    /// She stands in the side view holding <paramref name="item"/> along <paramref name="aim"/>: it goes back into the pouch (the take-out
    /// backwards, then a pat on the pouch when it is in view) and her arms hang at her sides; then <paramref name="then"/> (which
    /// usually turns her back to the front).
    /// </summary>
    void PutBack(string item, bool right, float aim, float speed, Action then)
    {
        if (_sprite.Rig is not { HasPouch: true } rig || !rig.HasPouchItem(item) || !_sprite.Current.StartsWith("shootbody")) { then(); return; }
        _pouching = true;
        rig.PouchInView = _sprite.Current == "shootbodyp_side";
        var keys = rig.FetchKeys(item, right, aim);
        var total = BowRig.Seconds(keys);
        speed = Math.Max(0.1f, speed);
        rig.BeginFetch(item, keys, total);
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t => rig.ApplyFetch(keys, t)), total, 0f, total / speed);
        if (rig.PouchInView)
        {
            var pat = rig.PatKeys(keys[0]);
            var seconds = BowRig.Seconds(pat);
            _tween.TweenMethod(Callable.From<float>(t => rig.ApplyFetch(pat, t)), 0f, seconds, seconds / speed);
        }
        _tween.Finished += () =>
        {
            _pouching = false;
            then();                                                      // (the turn hides the rig: only then is the pouch pose let go)
            rig.PouchMode = false;
        };
    }

    /// <summary>
    /// From the front, with the item not showing (she just landed after a trip by the claw line): she turns to the side with it in
    /// her hand, puts it back, turns to the front again; then <paramref name="done"/>. If she cannot right now, <paramref name="done"/> at once.
    /// </summary>
    void StowThen(string item, float aim, Action? done, float speed = 1f)
    {
        if (!CanAct || _walking || _turning || _sprite.Rig is not { HasPouch: true } rig || !rig.HasPouchItem(item)) { done?.Invoke(); return; }
        _wander.Stop();
        _pouching = true;
        var right = FacingRight;
        Turn(right, false, () =>
        {
            _sprite.Face(right);
            _sprite.Play(ShootBody(right));
            PutBack(item, right, aim, speed, () =>
            {
                _pouching = true;                                        // until she faces the front again
                Turn(right, true, () => { _pouching = false; UpdateAnimation(); ScheduleWander(); done?.Invoke(); });
            });
        });
    }

    /// <summary>Ends a take-out or put-back at once (called for every interruption, through StopTween).</summary>
    void EndPouch()
    {
        EndToss();
        _sprite.Rig?.EndNock();
        if (!_pouching && _sprite.Rig is not { PouchMode: true }) return;
        _pouching = false;
        if (_sprite.Rig is { } rig) rig.PouchMode = false;
    }

    /// <summary>How fast she fetches an arrow (1 = as drawn, about 0.55 s): drawn anew for every arrow between these two, so her
    /// shots do not come at a fixed beat.</summary>
    public float ArrowFetchSpeedMin { get; set; } = 1.3f;
    public float ArrowFetchSpeedMax { get; set; } = 2.6f;

    /// <summary>
    /// The bow is out and aimed (the rig is posed by <paramref name="pose"/>, which is called on every step, so she keeps aiming):
    /// her draw hand fetches an arrow from the pouch and lays it on the string; the steps are added to <paramref name="tween"/>.
    /// Without the art the arrow is simply there.
    /// </summary>
    void NockArrow(Tween tween, BowRig rig, Action pose, float handBack)
    {
        if (!rig.HasArrowFetch) { rig.ArrowOn = true; rig.HandBack = 0f; pose(); return; }
        rig.ArrowOn = false;
        rig.BeginNock(handBack);
        void Step(float t)
        {
            pose();
            rig.PouchInView = _sprite.Current == "shootbodyp_side";
            rig.ApplyNock(_sprite.FacingRight, t);
        }
        Step(0f);
        var total = rig.NockSeconds;
        var speed = Math.Max(0.1f, (float)GD.RandRange(Math.Min(ArrowFetchSpeedMin, ArrowFetchSpeedMax), Math.Max(ArrowFetchSpeedMin, ArrowFetchSpeedMax)));
        tween.TweenMethod(Callable.From<float>(Step), 0f, total, total / speed);
        tween.TweenCallback(Callable.From(() => { rig.EndNock(); rig.ArrowOn = true; rig.Pull = 0f; rig.HandBack = 0f; pose(); }));
    }

    /// <summary>Debug: the bow comes out, she fetches an arrow, holds it on the string, puts the arrow back and then the bow.</summary>
    string DebugArrow()
    {
        var rig = _sprite.Rig!;
        if (!rig.HasArrowFetch) return "no pouch art for the arrow";
        _wander.Stop();
        var right = Pointer().X > CentreX;
        var aim = Mathf.DegToRad(-20f);
        void Back() => PutBack("bow", right, aim, 1f, () =>
        {
            _pouching = true;
            Turn(right, true, () => { _pouching = false; UpdateAnimation(); ScheduleWander(); });
        });
        TakeOut("bow", right, () => aim, 1f, () =>
        {
            _pouching = true;
            rig.PouchMode = false;
            rig.ArrowKind = ArrowKind; rig.Aim = aim; rig.Pull = 0f; rig.HandBack = 0f;
            void Pose() { rig.Aim = aim; rig.Update(); }
            _tween = CreateTween();
            NockArrow(_tween, rig, Pose, 0f);
            _tween.TweenInterval(0.6);                                   // the arrow on the string
            var total = rig.NockSeconds;
            _tween.TweenCallback(Callable.From(() => { rig.ArrowOn = false; rig.BeginNock(0f); rig.ApplyNock(right, total); }));
            _tween.TweenMethod(Callable.From<float>(t => rig.ApplyNock(right, t)), total, 0f, total);
            _tween.TweenCallback(Callable.From(() => { rig.EndNock(); Pose(); }));
            _tween.Finished += Back;
        });
        return $"facing {(right ? "right" : "left")}: the bow comes out, her draw hand fetches an arrow and lays it on the string, then both go back";
    }

    /// <summary>Debug: she takes <paramref name="item"/> ("bow", "hook", "arrow") out of her pouch, holds it a moment and puts it back.</summary>
    public string DebugPouch(string item)
    {
        if (!DebugReady(out var why)) return why;
        if (item == "arrow" && _sprite.Rig is { HasPouch: true }) return DebugArrow();
        if (_sprite.Rig is not { HasPouch: true } rig || !rig.HasPouchItem(item)) return "no pouch art for that";
        _wander.Stop();
        var right = Pointer().X > CentreX;
        var aim = Mathf.DegToRad(item == "hook" ? -50f : -20f);
        TakeOut(item, right, () => aim, 1f, () =>
        {
            _pouching = true;                                            // she holds it out for a moment
            _tween = CreateTween();
            _tween.TweenInterval(0.6);
            _tween.Finished += () => PutBack(item, right, aim, 1f, () =>
            {
                _pouching = true;
                Turn(right, true, () => { _pouching = false; UpdateAnimation(); ScheduleWander(); });
            });
        });
        return right
            ? $"facing right (the pouch is in view): she reaches into it, pulls out the {item}, puts it back and pats the pouch"
            : $"facing left (the pouch is on her far hip): she reaches behind her, brings the {item} round, and puts it back the same way";
    }
}
