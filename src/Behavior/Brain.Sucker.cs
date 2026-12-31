using System;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The two arrows that hold the real pointer for a moment.
/// Sticky: a hit glues the pointer to the spot for the kind's 'stick' seconds, then the honey pops.
/// Sucker: the arrow is on a cord. It sticks to the pointer and she reels it toward her, bow up, hand over hand; the user can
/// pull against it, and a good tug away from her pops it off. It ends when the pointer is beside her, when it came off, or
/// after <see cref="ReelMaxSeconds"/>.
/// Both use the same hook as stealing: any click or the Escape key frees the pointer at once, and so does picking her up.
/// A per-frame step only while a cord is out.
/// </summary>
public partial class Brain
{
    /// <summary>The longest she keeps reeling (seconds), and how near her hand the pointer has to come to count as landed (px).</summary>
    public double ReelMaxSeconds { get; set; } = 9;
    public float ReelTo { get; set; } = 110f;

    /// <summary>Gremlin: the chance she does not leave it at landing the pointer but takes it off the cord and runs away with it.</summary>
    public double ReelStealChance { get; set; } = 0.5;
    bool _forceReelSteal;       // debug: this time she does

    enum CordState { None, Aiming, Flying, Stuck }

    CordWindow? _cord;
    CordState _cordState;
    ArrowKind _cordKind = new();
    Action? _cordResume;        // lets her lower the bow (she holds the aim while the cord is out)
    Vector2 _cordPut;           // where the pointer was last put
    float _cordEffort, _cordDue;
    double _cordAge;

    Tween? _stick;
    Vector2 _stickDir;

    /// <summary>For the quiet test and the debug window: the cord's window, whether a cord is out, whether the pointer is glued down.</summary>
    public CordWindow? Cord => _cord;
    public bool Reeling => _cordState == CordState.Stuck;
    public bool CordOut => _cordState != CordState.None;
    public bool PointerStuck => _stick != null;

    Vector2 PointerNow() { var q = _body.Pointer(); return new Vector2(q.X, q.Y); }

    // ---- sticky ----

    void StickPointer(ArrowKind kind, Vector2 dir)
    {
        var at = PointerNow();
        _stickDir = dir;
        _sensor.SetCursorGrab(true);
        _arrow!.Hold(() => at);
        if (kind.HitLines.Length > 0) Say(kind.HitLines);
        if (Pesters) Face("poke_hit");
        LastArrowEvent = "stuck";
        _stick = CreateTween();
        _stick.TweenMethod(Callable.From<float>(_ => _sensor.MoveCursor((int)at.X, (int)at.Y)), 0f, 1f, kind.Stick);
        _stick.TweenCallback(Callable.From(() => EndStick("unstuck")));
    }

    /// <summary>The honey lets go (in time, or because the user clicked): it pops into drops.</summary>
    void EndStick(string what, bool quiet = false)
    {
        if (_stick == null) return;
        _stick.Kill();
        _stick = null;
        _sensor.SetCursorGrab(false);
        if (_vines) { _vines = false; _body.LoosenVines(); return; }          // (a wand's vine, not the honey arrow: Brain.Wands.cs)
        if (quiet) { _arrow?.Stop(); return; }
        LastArrowEvent = what;
        _arrow?.Burst(_stickDir);
    }

    // ---- sucker on a cord ----

    /// <summary>She is about to shoot the sucker: the cord's window goes over the space between her and the pointer now, so that it
    /// has drawn itself empty by the time the arrow flies.</summary>
    void BeginCord(ArrowKind kind)
    {
        if (_cord == null)
        {
            _cord = new CordWindow();
            AddChild(_cord);
            _cord.Open(_body.EyePoint);
        }
        _cordKind = kind;
        var me = (Vector2)_body.EyePoint;
        var box = new Rect2(me, Vector2.Zero).Expand(PointerNow()).Grow(520f).Intersection(ScreensBounds());
        _cord.Begin(new Rect2I((Vector2I)box.Position.Floor(), (Vector2I)box.Size.Floor()));
        _cordState = CordState.Aiming;
        _cordResume = null;
        SetProcess(true);
    }

    /// <summary>Asked by the body after the release: true = the cord is still out, she keeps the bow up until <paramref name="resume"/>.</summary>
    bool HoldForCord(Action resume)
    {
        if (_cordState is CordState.None or CordState.Aiming) return false;
        _cordResume = resume;
        return true;
    }

    void FireSucker(ArrowKind kind, Vector2 from, float speed)
    {
        if (_cordState != CordState.Aiming) BeginCord(kind);
        _cordState = CordState.Flying;
        _arrow!.Fire(from, PointerNow, speed, _ => SuckerStuck(), commitRange: _rng.RandfRange(200f, 340f), hitRadius: _rng.RandfRange(36f, 50f),
            bounds: ScreensBounds(), missed: _ => EndCord("miss"), turnRate: _rng.RandfRange(0.6f, 1.2f));
    }

    void SuckerStuck()
    {
        if (_cordState != CordState.Flying) return;
        _cordState = CordState.Stuck;
        _cordPut = PointerNow();
        _cordEffort = 0; _cordDue = 0; _cordAge = 0;
        _sensor.SetCursorGrab(true);
        _arrow!.Hold(PointerNow, () => _body.BowGrip);
        if (_cordKind.HitLines.Length > 0) Say(_cordKind.HitLines);
        Face("steal_start");
        LastArrowEvent = "stuck";
    }

    public override void _Process(double delta)
    {
        if (_cordState == CordState.None) { SetProcess(false); return; }
        if (_cordState == CordState.Aiming) { if (!_body.Shooting) EndCord("", quiet: true); return; }      // (the shot never came)
        if (!_body.Shooting) { EndCord("", quiet: true); return; }                                           // picked up, fell, hidden...
        var dt = (float)Math.Clamp(delta, 0.001, 0.05);
        var grip = _body.BowGrip;
        if (_cordState == CordState.Flying)
        {
            _cord!.Set(grip, _arrow!.Tail, slack: 0.5f);
            return;
        }
        // Stuck: a tug of war. The pointer goes where the user moves it, plus her pull toward her hand. What the user moved it
        // away from her since the last frame adds to the effort, which fades again; enough of it at once pops the cup off.
        var now = PointerNow();
        var toHer = grip - now;
        var dist = toHer.Length();
        var dir = dist > 1f ? toHer / dist : Vector2.Zero;
        var away = -(now - _cordPut).Dot(dir);
        _cordEffort = _cordEffort * Mathf.Exp(-1.6f * dt) + Math.Max(0f, away);
        _cordAge += dt;
        _cord!.Set(grip, _arrow!.Tail, slack: Mathf.Clamp(1f - _cordEffort / 60f, 0f, 1f) * 0.25f);
        if (dist <= ReelTo)
        {
            var steals = Mischief == "gremlin" && !StreamerOn && (_forceReelSteal || _rng.Randf() < ReelStealChance);
            EndCord(steals ? "snatched" : "reeled");
            return;
        }
        if (_cordEffort >= _cordKind.PullFree || _cordAge >= ReelMaxSeconds || !((Rect2)_cord.Box).HasPoint(now)) { EndCord("pulled"); return; }
        _cordDue += _cordKind.Reel * dt;
        var whole = Mathf.Floor(_cordDue);                              // whole pixels only: the rest waits for the next frame
        _cordDue -= whole;
        _cordPut = (now + dir * Math.Min(whole, dist - ReelTo + 1f)).Round();
        if (whole > 0) _sensor.MoveCursor((int)_cordPut.X, (int)_cordPut.Y); else _cordPut = now;
    }

    /// <summary>The cord is put away. <paramref name="what"/>: "reeled" (she landed the pointer), "snatched" (landed, and she keeps it), "pulled" (it came off),
    /// "taken" (a click or Escape), "miss" (the arrow never stuck).</summary>
    void EndCord(string what, bool quiet = false)
    {
        if (_cordState == CordState.None) return;
        var stuck = _cordState == CordState.Stuck;
        _cordState = CordState.None;
        SetProcess(false);
        _cord?.End();
        if (stuck && what != "snatched") _sensor.SetCursorGrab(false);
        var resume = _cordResume;
        _cordResume = null;
        if (quiet) { _arrow?.Stop(); return; }
        LastArrowEvent = what;
        switch (what)
        {
            case "reeled":
                _arrow?.Stop();
                Say(_cordKind.WonLines.Length > 0 ? _cordKind.WonLines : _remarks.StealDoneSay);
                Face("steal_done");
                break;
            case "snatched":                                    // into her free hand it goes; the bow is put away in a hurry, and off she runs
                _arrow?.Stop();
                _body.HurryBow = true;
                Snatched(_remarks.StealReelSay);
                break;
            case "miss":
                _arrow?.FadeOut(0.8);
                if (Pesters) { Say(_remarks.PokeMissSay, on: "poke_miss"); Face("poke_miss"); }
                break;
            default:
                _arrow?.FadeOut(0.15);
                Say(_cordKind.LostLines.Length > 0 ? _cordKind.LostLines : _remarks.StealLostSay);
                Face("steal_lost");
                break;
        }
        resume?.Invoke();
    }
}
