using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

// The claw line: she aims a hand-held reel at the top edge of a window, shoots its claw into the edge on a cord, is reeled up
// hanging from it by one hand, and vaults onto the window. It gets her onto windows that are too high to hop onto.
// Aiming reuses the bow's still body and arms (BowRig in hook mode); the cord and the head are drawn in their own window
// (HookWindow). Runs in the frame callback only while the move lasts; the window she aims at is followed through the
// desktop's own moved/gone events.
public partial class BodyController
{
    /// <summary>Speed of the claw in flight and the fastest she is reeled in (px/s), and how quickly the reel gets up to speed (px/s^2).</summary>
    public float HookSpeed { get; set; } = 2600f;
    public float ReelSpeed { get; set; } = 1500f;
    public float ReelAccel { get; set; } = 7000f;
    /// <summary>Seconds she takes to raise the device and aim, and how long the claw bites before the reel pulls.</summary>
    public double HookAimSeconds { get; set; } = 0.4;
    public double HookBiteSeconds { get; set; } = 0.1;
    /// <summary>The longest line (px), and how far above her raised hand the edge must be for the line to be worth it.</summary>
    public float HookMaxLength { get; set; } = 5000f;
    public float HookMinRise { get; set; } = 60f;
    /// <summary>From a window she also shoots sideways or down at another one, if the bite point is at least this far to the side (px).</summary>
    public float HookMinSide { get; set; } = 160f;
    /// <summary>Choosing among the windows in reach: a window this far away (px) is half as likely as one right beside her.</summary>
    public float HookNearness { get; set; } = 1500f;

    // The ceiling swing, for long trips: the claw bites the top of the monitor between her and where she wants to go, the reel lifts
    // her off the ground, she swings across under it like a pendulum, lets go on the far side and flies the rest of the way.
    /// <summary>The shortest trip (px) worth a swing, gravity while she swings and flies (px/s^2), and the fastest she may swing (px/s).</summary>
    public int HookSwingMinTrip { get; set; } = 900;
    /// <summary>How far to the side of her the claw bites the ceiling, as parts of the height from the ceiling to her raised hand: a narrow arc
    /// hardly carries her anywhere, a very wide one throws her too hard. She travels about <see cref="HookSwingGain"/> times that distance.</summary>
    public (float Min, float Max) HookSwingArc { get; set; } = (0.7f, 1.15f);
    public float HookSwingGain { get; set; } = 2.3f;
    /// <summary>How fast her hanging body turns into line with the cord, and upright again once she has let go (rad/s).</summary>
    public float HookTurnRate { get; set; } = 10f;
    /// <summary>The claw bites a window's edge up to this far (px) either side of the point nearest to her.</summary>
    public int HookSpread { get; set; } = 320;
    /// <summary>From a window too near the ceiling to swing under it, the reel flings her instead: its speed (px/s), and the part of the cord she is pulled along before she lets go.</summary>
    public float HookFlingSpeed { get; set; } = 1900f;
    public float HookFlingPull { get; set; } = 0.55f;
    public float HookGravity { get; set; } = 3000f;
    public float HookSwingMaxSpeed { get; set; } = 2600f;
    /// <summary>The cord is reeled in to this part of the height from the ceiling to her raised hand; she lets go at this part of her starting angle.</summary>
    public float HookSwingLength { get; set; } = 0.6f;
    public float HookReleaseAt { get; set; } = 0.75f;
    /// <summary>Coming down faster than this (px/s) she does not land on her feet: she tumbles.</summary>
    public float HookTumbleSpeed { get; set; } = 2500f;

    bool _hookCeiling, _hookFling;
    float _flingStop;
    float _swTheta, _swTheta0, _swOmega, _swL, _swL1;
    double _swT;
    Vector2 _flyPos, _flyVel;

    enum HookPhase { Draw, Aim, Fly, Bite, Reel, Swing, Flight }

    bool _hookActive;
    HookPhase _hookPhase;
    double _hookT;
    WindowId _hookTarget;
    DesktopRect _hookRect;
    Vector2 _hookAnchor, _hookHead, _hookHand;
    Vector2I _hookGrip;
    float _reelV, _hookAngle;

    /// <summary>How far her whole body is turned to hang in line with the cord (radians, clockwise; 0 = upright).</summary>
    public float HookAngle => _hookActive ? _hookAngle : 0f;
    Action? _hookDone;
    HookWindow? _hookWin;

    /// <summary>True from the moment she raises the claw line until she lets go of it.</summary>
    public bool Hooking => _hookActive;
    /// <summary>True while the cord is out (its window shows).</summary>
    public bool HookLineShowing => _hookWin is { Active: true };

    /// <summary>Where on the window's top edge the claw bites: as near to her as the edge allows, on her screen, where nothing covers it.</summary>
    bool HookAnchorFor(WindowId id, DesktopRect r, out Vector2 anchor)
    {
        anchor = default;
        var lo = r.X + 24;
        var hi = r.Right - 24;
        if (lo > hi) return false;
        // somewhere around the point nearest to her, not always that very point
        var nearest = Math.Clamp(CentreX, lo, hi);
        var around = GD.RandRange(Math.Max(lo, nearest - HookSpread), Math.Min(hi, nearest + HookSpread));       // the spread is taken along the edge itself
        foreach (var x in new[] { around, nearest, (lo + hi) / 2, lo, hi })
        {
            var screen = ScreenAtX(x);                                   // on any monitor, but on one
            if (x < screen.Position.X || x >= screen.End.X || !_sensor.IsTopEdgeVisible(id, x)) continue;
            anchor = new Vector2(x, r.Y);
            return true;
        }
        return false;
    }

    /// <summary>
    /// Shoots the claw line at the top edge of window <paramref name="id"/> and is pulled up onto it; <paramref name="done"/> comes when
    /// she stands there. False (and nothing happens) if she is busy, has no claw line art, or the edge is not above her and in reach.
    /// </summary>
    public bool HookTo(WindowId id, Action? done = null)
    {
        if (!CanAct || _hookActive) return false;
        if (_sprite.Rig is not { Loaded: true, HasHook: true } rig || !_sprite.HasAnimation("shootbody_side")) return false;
        if (HookCheck(id, out var r, out var anchor, out var grip) != null) return false;

        StopTween();
        _wander.Stop();
        TakeClaw();
        _hookActive = true;
        _hookCeiling = false;
        _grabCaught = false; _grabReach = 0f;
        _hookFling = false;
        _hookPhase = HookPhase.Draw;
        _hookT = 0;
        _hookTarget = id; _hookRect = r; _hookAnchor = anchor; _hookGrip = grip; _hookDone = done;
        OpenHookLine();
        SetProcess(true);
        HookDraw(rig);
        return true;
    }

    /// <summary>
    /// Can the line take her up to window <paramref name="id"/> from where she is? Null if so (with the window's bounds, the point the
    /// claw bites and her grip point), otherwise the reason in words (for the debug menu).
    /// </summary>
    string? HookCheck(WindowId id, out DesktopRect r, out Vector2 anchor, out Vector2I grip)
    {
        r = default; anchor = default; grip = default;
        if (id.IsNone || id == Perch) return "she stands on it";
        var hang = _sprite.HasAnimation("grab2_start") ? "grab2_start" : "grab1_start";
        if (!_sprite.TryGetAnchor(hang, out grip)) return "no hanging pose";
        if (!_sensor.TryGetBounds(id, out r)) return "it is gone";
        var screenTop = ScreenAtX(r.X + r.Width / 2).Position.Y;            // the monitor the window is on, which need not be hers
        if (!_sensor.IsStandable(id, screenTop + BodySprite.Headroom))
            return r.Y < screenTop + BodySprite.Headroom ? $"no room to stand on it (its top edge is {r.Y - screenTop} px below the top of the screen, she needs {BodySprite.Headroom}; a maximized window never has it)" : "it cannot be stood on";
        if (!HookAnchorFor(id, r, out anchor)) return "its top edge is covered by another window, or off the monitors";
        var hand = (Vector2)(_win.Position + grip);
        if (State == BodyState.Perched)
        {
            // from one window to another: sideways or downward is fine too, as long as it is a real trip
            if (Math.Abs(anchor.X - hand.X) < HookMinSide && anchor.Y > hand.Y - HookMinRise) return $"too close to the window she stands on (needs {(int)HookMinSide} px sideways or {(int)HookMinRise} px up)";
        }
        else if (anchor.Y > hand.Y - HookMinRise) return $"its top edge is not high enough above her raised hand ({(int)(hand.Y - anchor.Y)} px, needs {(int)HookMinRise})";
        if (anchor.DistanceTo(hand) > HookMaxLength) return $"too far ({(int)anchor.DistanceTo(hand)} px, the line is {(int)HookMaxLength})";
        return null;
    }

    /// <summary>
    /// A long trip along the ground by the ceiling: she hooks the top of the monitor about halfway to <paramref name="targetCentreX"/>
    /// (desktop x, also on another monitor), swings across and lands near it; <paramref name="done"/> comes when she has landed.
    /// From a window she swings the same way if the ceiling is high enough above her; if not (most windows she can stand on are
    /// near the top), the claw bites the ceiling far to the side and the reel flings her along the cord: she lets go partway and flies.
    /// False if she is busy, the trip is too short, or a full-screen window is in front.
    /// </summary>
    /// <para>With <paramref name="grab"/> she also tries to snatch the pointer on the way (see BodyController.SwingGrab.cs): the swing is laid
    /// so that her free hand passes it, however short the trip. If no swing gets there it is an ordinary one, or with
    /// <paramref name="onlyIfReached"/> none at all.</para>
    public bool HookSwingTo(int targetCentreX, Action? done = null, SwingGrab? grab = null, bool onlyIfReached = false)
    {
        if (!CanAct || _hookActive || FullscreenInFront()) return false;
        if (_sprite.Rig is not { Loaded: true, HasHook: true } rig || !_sprite.HasAnimation("shootbody_side")) return false;
        var hang = _sprite.HasAnimation("grab2_start") ? "grab2_start" : "grab1_start";
        if (!_sprite.TryGetAnchor(hang, out var grip)) return false;
        var hand = (Vector2)(_win.Position + grip);
        var trip = Math.Abs(targetCentreX - CentreX);
        var plan = grab is not { Snatch: true } ? null : PlanGrab(hand, hang.Replace("_start", ""), grab.Pointer());
        if (plan == null && (onlyIfReached || trip < HookSwingMinTrip)) return false;
        var passes = plan != null;                                       // the swing is laid to pass the pointer
        var side = Math.Sign(targetCentreX - CentreX);
        var height = hand.Y - UsableRect().Position.Y;
        var fling = State == BodyState.Perched && height < 300f;         // no room to swing under the ceiling
        if (plan == null && !fling && HookAimsLanding) plan = PlanLanding(hand, grip, targetCentreX);
        var ax = hand.X;
        var top = 0;
        if (plan is { } p) { fling = false; ax = p.Anchor.X; top = (int)p.Anchor.Y; }
        for (var pass = 0; plan == null && pass < 2; pass++)                             // the bite point's monitor may have another top: once more with its height
        {
            if (fling ? height < 12f : height < 300f) return false;
            ax = hand.X + side * (fling ? Mathf.Clamp(trip * 0.5f, 450f, 1100f) : Mathf.Clamp(trip / HookSwingGain, height * HookSwingArc.Min, height * HookSwingArc.Max));
            var screen = ScreenAtX((int)ax);                             // any monitor: the swing may carry her over to the next one
            ax = Mathf.Clamp(ax, screen.Position.X + 4, screen.End.X - 4);
            top = screen.Position.Y;
            height = hand.Y - top;
        }
        if (plan == null && (fling ? height < 12f || Math.Abs(ax - hand.X) < 350f : height < 300f || Math.Abs(ax - hand.X) < height * HookSwingArc.Min * 0.8f)) return false;       // no ceiling far enough to that side

        StopTween();
        _wander.Stop();
        TakeClaw();
        _hookActive = true;
        _hookCeiling = true;
        _hookFling = fling;
        _hookPhase = HookPhase.Draw;
        _hookT = 0;
        _hookTarget = WindowId.None; _hookAnchor = new Vector2(ax, top); _hookGrip = grip; _hookDone = done;
        _swingGrab = grab; _grabPlanned = passes; _grabCaught = false; _grabReach = 0f;
        _swTarget = targetCentreX;
        if (passes) _grabPlannedAt = grab!.Pointer();
        _swL1 = plan?.Length ?? (fling ? height : Mathf.Clamp(height * HookSwingLength, 200f, Math.Max(200f, height - 80f)));
        OpenHookLine();
        SetProcess(true);
        HookDraw(rig);
        return true;
    }

    /// <summary>Picks a window whose top edge the line can reach (any height) and goes up to it. False if there is none.</summary>
    public bool TryHookClimb(Action? done = null, Func<DesktopRect, bool>? fits = null)
    {
        // every window the line can reach, on any monitor; nearer ones are more likely, but not certain
        var options = new List<(WindowId Id, float Weight)>();
        var hand = Vector2.Zero;
        foreach (var id in _sensor.StandableWindows(int.MinValue))
        {
            if (id == Perch || OffLimits(id) || HookCheck(id, out var r, out var anchor, out var grip) != null || (fits != null && !fits(r))) continue;
            hand = (Vector2)(_win.Position + grip);
            options.Add((id, 1f / (1f + anchor.DistanceTo(hand) / HookNearness)));
        }
        while (options.Count > 0)
        {
            var total = 0f;
            foreach (var o in options) total += o.Weight;
            var pick = GD.Randf() * total;
            var i = 0;
            while (i < options.Count - 1 && pick > options[i].Weight) { pick -= options[i].Weight; i++; }
            if (HookTo(options[i].Id, done)) return true;
            options.RemoveAt(i);
        }
        return false;
    }

    /// <summary>The aim the device is held at before she raises it (radians): where the take-out ends and the put-back starts.</summary>
    static readonly float HookRestAim = Mathf.DegToRad(-50f);
    /// <summary>How much faster than usual the device comes out of the pouch when she is making off with the pointer.</summary>
    public float HookGetawayDraw { get; set; } = 2.8f;
    bool _hookFast;

    /// <summary>First the device comes out of her pouch (she turns to face the edge, reaches in, pulls it out); then she aims.</summary>
    void HookDraw(BowRig rig)
    {
        var speed = _hookFast ? HookGetawayDraw : 1f;
        _hookFast = false;
        TakeOut("hook", _hookAnchor.X > CentreX, () => HookRestAim, speed, () =>
        {
            if (!_hookActive) return;
            rig.PouchMode = false;
            _clawClock.Restart();
            rig.ClawMoment = _clawClock.Now;
            rig.HookHeadOn = true;
            rig.HookMode = true;
            rig.Pull = 0; rig.HandBack = 2f;
            _hookT = 0;
            _hookPhase = HookPhase.Aim;
            HookPose(0f);
        });
    }

    /// <summary>The aiming pose: she faces the edge and points the device at it; <paramref name="raise"/> 0..1 brings it up from her side.</summary>
    void HookPose(float raise)
    {
        if (_sprite.Rig is not { } rig) return;
        var right = _hookAnchor.X > CentreX;
        if (right != FacingRight || !_sprite.Current.StartsWith("shootbody"))
        {
            FacingRight = right;
            _sprite.Face(right);
            _sprite.Play(right && _sprite.HasAnimation("shootbodyp_side") ? "shootbodyp_side" : "shootbody_side");   // the pouch is on her right hip
        }
        var shoulder = (Vector2)_win.Position + _sprite.RigPointInWindow(rig.NearShoulder);
        var elev = Mathf.Atan2(shoulder.Y - _hookAnchor.Y, Math.Max(1f, Math.Abs(_hookAnchor.X - shoulder.X)));
        rig.Aim = Mathf.Lerp(HookRestAim, Mathf.Clamp(elev, Mathf.DegToRad(-75f), Mathf.DegToRad(88f)), raise);
        rig.Update();
    }

    /// <summary>
    /// Opens the cord's window over everything the line will cross, empty, as soon as she starts to aim: by the time the head flies
    /// the window has drawn itself a few times (see HookWindow.Begin and the window region rule).
    /// </summary>
    void OpenHookLine()
    {
        var box = new Rect2(_win.Position, _win.Size).Expand(_hookAnchor);
        if (_hookCeiling)
        {
            // the swing mirrors her to the far side of the bite point (she lets go before the end of it)
            var reach = Math.Abs(_hookAnchor.X - (_win.Position.X + _hookGrip.X));
            box = box.Expand(new Vector2(_hookAnchor.X + reach, _hookAnchor.Y)).Expand(new Vector2(_hookAnchor.X - reach, _hookAnchor.Y));
        }
        box = box.Grow(150f);
        HookLine()?.Begin(new Rect2I((Vector2I)box.Position.Floor(), (Vector2I)box.Size.Ceil()), _hookAnchor.X > CentreX);      // (the way HookDraw faces her)
    }

    Vector2 HookMuzzle() => _sprite.Rig is { } rig ? (Vector2)_win.Position + _sprite.RigPointInWindow(rig.HookMuzzle) : (Vector2)_win.Position;

    readonly GearArt.ClawClock _clawClock = new();

    /// <summary>Draws the line as it is now, and tells the device in her hand what moment it is (see HookWindow.Set).</summary>
    void ShowLine(float dt, Vector2 cordFrom, Vector2 headTip, Vector2 dir, bool bitten, Vector2? deviceGrip = null)
    {
        var moment = _clawClock.Step(dt, -1f, cordFrom.DistanceTo(headTip) / BodySprite.ArtScale, bitten);
        if (_sprite.Rig is { } rig) rig.ClawMoment = moment;
        _hookWin?.Set(cordFrom, headTip, dir, moment, deviceGrip);
    }

    HookWindow? HookLine()
    {
        if (_sprite.Rig?.Claw is not { } claw) return null;
        if (_hookWin != null) { _hookWin.Claw = claw; return _hookWin; }
        _hookWin = new HookWindow(BodySprite.ArtScale) { Claw = claw };
        AddChild(_hookWin);
        _hookWin.Open(_win.Position);                                   // shown once, tiny and held; never hidden again (see HookWindow)
        return _hookWin;
    }

    /// <summary>
    /// One step of the swing: a pendulum about <paramref name="anchor"/> whose cord is reeled in to <paramref name="toLength"/>, never so
    /// long that her soles touch the ground. Returns the reel's speed (px/s, negative = shorter). Also used to try a swing out beforehand.
    /// </summary>
    float SwingStep(Vector2 anchor, int gripY, float toLength, float dt, ref float theta, ref float omega, ref float length)
    {
        var reel = length > toLength ? -Math.Min(ReelSpeed, (length - toLength) / dt) : 0f;
        omega += (-(HookGravity / length) * Mathf.Sin(theta) - 2f * reel / length * omega) * dt;
        omega = Mathf.Clamp(omega, -HookSwingMaxSpeed / length, HookSwingMaxSpeed / length);
        length += reel * dt;
        theta += omega * dt;
        var soles = BodySprite.FeetY - gripY + 12f;
        var room = GroundYAt((int)(anchor.X + length * Mathf.Sin(theta))) + BodySprite.FeetY - anchor.Y - soles;
        if (length * Mathf.Cos(theta) > room) length = Math.Max(120f, room / Math.Max(0.2f, Mathf.Cos(theta)));
        return reel;
    }

    /// <summary>On the far side of the bite point and far enough up it (or swinging back already): time to let go.</summary>
    bool SwingOver(float theta0, float theta, float omega) =>
        theta * Math.Sign(theta0) < 0 && (Math.Abs(theta) >= Math.Abs(theta0) * HookReleaseAt || omega * Math.Sign(theta0) >= 0);

    void HookStep(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.05);
        if (Asleep || State is BodyState.Carried or BodyState.Falling || _sprite.Rig is not { } rig) { EndHook(); return; }
        switch (_hookPhase)
        {
            case HookPhase.Draw:
                return;                                                  // the device is coming out of her pouch (TakeOut runs it)
            case HookPhase.Aim:
            {
                _hookT += dt;
                var k = (float)Math.Min(1.0, _hookT / HookAimSeconds);
                HookPose(k * k * (3f - 2f * k));
                rig.ClawMoment = _clawClock.Step(dt, k);
                if (_hookT < HookAimSeconds + 0.12) return;
                // fire: the head leaves the device, the cord's window opens over everything the line will cross
                var tip = (Vector2)_win.Position + _sprite.RigPointInWindow(rig.HookTip);
                rig.HookHeadOn = false;
                _hookHead = tip;
                _hookPhase = HookPhase.Fly;
                return;
            }
            case HookPhase.Fly:
            {
                HookPose(1f);                                           // the edge may move: she keeps pointing at it
                var muzzle = HookMuzzle();
                var to = _hookAnchor - _hookHead;
                var step = HookSpeed * dt;
                var arrived = to.Length() <= step;
                _hookHead = arrived ? _hookAnchor : _hookHead + to.Normalized() * step;
                ShowLine(dt, muzzle, _hookHead, _hookAnchor - muzzle, arrived);
                if (arrived) { _hookPhase = HookPhase.Bite; _hookT = 0; }
                return;
            }
            case HookPhase.Bite:
            {
                _hookT += dt;
                var muzzle = HookMuzzle();
                ShowLine(dt, muzzle, _hookAnchor, _hookAnchor - muzzle, true);
                if (_hookT < HookBiteSeconds) return;
                // the reel pulls: she throws her arm up and hangs from the device by one hand
                rig.HookMode = false;
                _swungOff = !Perch.IsNone && _sensor.TryGetBounds(Perch, out var off0) ? off0 : null;
                Perch = WindowId.None;
                SetState(BodyState.Hopping);
                _sprite.Play(_sprite.HasAnimation("grab2_start") ? "grab2_start" : "grab1_start");
                _hookHand = (Vector2)(_win.Position + _hookGrip);
                _reelV = 0; _hookAngle = 0;
                ResetDangle();
                _hookHandV = 0f; _hookLastHandX = _hookHand.X; _hookLastAngle = 0f;
                _hookPhase = HookPhase.Reel;
                if (_hookFling) { _flingFull = (_hookAnchor - _hookHand).Length(); _flingStop = _flingFull * (1f - HookFlingPull); _flingSpeed = FlingSpeed(); }
                else if (_hookCeiling)
                {
                    var off = _hookHand - _hookAnchor;                   // she hangs at (sin, cos) * length from the bite point
                    _swL = off.Length();
                    _swTheta = _swTheta0 = Mathf.Atan2(off.X, off.Y);
                    _swOmega = 0; _swT = 0;
                    ReplanGrab();                                        // the pointer may have moved since she took aim
                    _hookPhase = HookPhase.Swing;
                    SpecialMove?.Invoke("hook");
                }
                ShowLine(dt, _hookHand, _hookAnchor, _hookAnchor - _hookHand, true, _hookHand);
                return;
            }
            case HookPhase.Reel:
            {
                var d = _hookAnchor - _hookHand;
                var dist = d.Length();
                _reelV = Math.Min(_hookFling ? _flingSpeed : ReelSpeed, _reelV + ReelAccel * dt);
                var dir = d / dist;
                if (_hookFling && (dist <= _flingStop || dist < _flingFull * 0.92f && LetGoNow(Math.Sign(_hookAnchor.X - _hookHand.X), dir * _reelV, 1f)))
                {
                    // flung: she lets go partway along the cord and flies on with the reel's speed
                    _flyVel = dir * _reelV;
                    _flyPos = (Vector2)_win.Position + _sprite.TumbleShift;      // (near the ceiling the window was slid back: she is where she is drawn)
                    _hookWin?.End();
                    _hookAngle = Mathf.Wrap(_sprite.HangBodyAngle, -Mathf.Pi, Mathf.Pi);     // the falling body starts as the hanging one was turned
                    _sprite.Play("fall");
                    _hookPhase = HookPhase.Flight;
                    return;
                }
                if (dist <= 14f + _reelV * dt) { HookArrived(); return; }
                _hookHand += dir * _reelV * dt;
                PlaceHanging(dir, dt);
                GrabStep();
                ShowLine(dt, _hookHand, _hookAnchor, dir, true, _hookHand);
                return;
            }
            case HookPhase.Swing:
            {
                // a pendulum whose cord gets shorter: reeling in lifts her off the ground and speeds the swing up
                _swT += dt;
                // (in small steps of one size, so that a slow frame does not make it another swing than the one she planned)
                var reel = 0f;
                var steps = Math.Max(1, Mathf.CeilToInt(dt * 120f));
                for (var i = 0; i < steps && (i == 0 || !SwingOver(_swTheta0, _swTheta, _swOmega)); i++) reel = SwingStep(_hookAnchor, _hookGrip.Y, _swL1, dt / steps, ref _swTheta, ref _swOmega, ref _swL);
                var along = new Vector2(Mathf.Sin(_swTheta), Mathf.Cos(_swTheta));
                _hookHand = _hookAnchor + along * _swL;
                PlaceHanging(-along, dt);
                GrabStep();
                ShowLine(dt, _hookHand, _hookAnchor, -along, true, _hookHand);
                var side = -Math.Sign(_swTheta0);
                var due = LetGoNow(side, SwingVelocity(_swTheta, _swOmega, _swL, reel), _swTheta * side);
                if (!due && !SwingOver(_swTheta0, _swTheta, _swOmega) && _swT < 4.0) return;
                // she lets go: the claw comes loose, and she flies on with the speed of the swing
                _flyVel = SwingVelocity(_swTheta, _swOmega, _swL, reel);
                _flyPos = (Vector2)_win.Position + _sprite.TumbleShift;      // (near the ceiling the window was slid back: she is where she is drawn)
                _hookWin?.End();
                _hookAngle = Mathf.Wrap(_sprite.HangBodyAngle, -Mathf.Pi, Mathf.Pi);
                _sprite.Play("fall");                                   // (Play straightens her and changes the region only once the new picture is drawn)
                _hookPhase = HookPhase.Flight;
                return;
            }
            case HookPhase.Flight:
            {
                _hookAngle = Mathf.MoveToward(_hookAngle, 0f, HookTurnRate * 0.7f * dt);     // she rights herself in the air
                var prevFeet = _flyPos.Y + BodySprite.FeetY;
                _flyPos += _flyVel * dt + new Vector2(0f, HookGravity * dt * dt / 2f);
                _flyVel.Y += HookGravity * dt;
                var screens = Screens();
                if (screens.Count > 0)                                   // the outer edge of the monitors stops her sideways
                {
                    var minX = int.MaxValue; var maxX = int.MinValue;
                    foreach (var sc in screens) { minX = Math.Min(minX, sc.Position.X); maxX = Math.Max(maxX, sc.End.X); }
                    if (_flyPos.X < minX) { _flyPos.X = minX; _flyVel.X = Math.Max(0f, _flyVel.X) * 0.2f; }
                    if (_flyPos.X > maxX - _win.Size.X) { _flyPos.X = maxX - _win.Size.X; _flyVel.X = Math.Min(0f, _flyVel.X) * 0.2f; }
                }
                // landing: the top edge of a window she passes on the way down, or the ground
                var centre = (int)_flyPos.X + _win.Size.X / 2;
                var feet = _flyPos.Y + BodySprite.FeetY;
                var onto = WindowId.None;
                if (_flyVel.Y > 0)
                {
                    var below = _sensor.FindPerchBelow(centre, (int)prevFeet, PerchMinTopY);
                    if (!below.IsNone && _sensor.TryGetBounds(below, out var r) && feet >= r.Y) onto = below;
                }
                var groundY = GroundYAt(centre);
                var onGround = onto.IsNone && _flyPos.Y >= groundY && _flyVel.Y > 0;
                if (onto.IsNone && !onGround)
                {
                    PlaceFlying();
                    GrabStep();
                    PounceFromFlight();
                    return;
                }
                var done = _hookDone;
                var speed = _flyVel;
                var turned = _hookAngle;
                var thief = _swingGrab;                                 // after the pointer: no time to pack the device away, with it or without
                _swingGrab = null;                                            // she got there: nothing was cut short
                EndHook();
                _win.Position = new Vector2I(Mathf.RoundToInt(_flyPos.X), onGround ? groundY : Mathf.RoundToInt(_flyPos.Y));
                var springs = thief is { Pounce: not null } && !_grabCaught && PounceInReach(thief.Pointer());      // she bounces straight off at it
                if (onGround && !springs && speed.Length() > HookTumbleSpeed)
                {
                    // too fast to land on her feet: she bounces and rolls, then stands up
                    SetState(BodyState.Ground);
                    if (StartTumble(new Vector2(speed.X * 0.7f, -Math.Abs(speed.Y) * 0.3f), Math.Sign(speed.X) * 7f, turned)) { done?.Invoke(); return; }
                }
                if (onGround) { StartOnGround(); LandSquash(1f); }
                else { SetState(BodyState.Ground); if (!PerchOn(onto, false)) Fall(); else LandSquash(0.8f); }
                if (StowAfterHook && thief == null && State is BodyState.Ground or BodyState.Perched) StowThen("hook", HookRestAim, done);     // the device goes back in her pouch
                else done?.Invoke();
                return;
            }
        }
    }

    /// <summary>Her hand is at the edge: the line is put away and she vaults up onto the window (or drops, if it can no longer be stood on).</summary>
    /// <summary>
    /// She hangs from the device by one hand, and her WHOLE body is turned to hang in line with the cord (her raised arm points at the
    /// bite point, <paramref name="toBite"/>), whatever its direction. The hanging animation keeps playing; the sprite is turned about
    /// the middle of her window (as when she tumbles: a circle is the region, so no region has to follow the turn), and the window
    /// is placed so that the turned gripping hand is exactly at the device.
    /// </summary>
    void PlaceHanging(Vector2 toBite, float dt)
    {
        var want = Mathf.Atan2(toBite.X, -toBite.Y);
        var step = HookTurnRate * dt;
        _hookAngle += Mathf.Clamp(Mathf.AngleDifference(_hookAngle, want), -step, step);
        // under the arm that holds the device her body dangles as it does from the pointer (no wriggling of her own on the way)
        var handV = Mathf.Lerp(_hookHandV, (_hookHand.X - _hookLastHandX) / dt, 1f - Mathf.Exp(-dt / 0.05f));
        DangleStep(dt, (handV - _hookHandV) / dt, Mathf.AngleDifference(_hookLastAngle, _hookAngle) / dt, false);
        _hookHandV = handV; _hookLastHandX = _hookHand.X; _hookLastAngle = _hookAngle;
        var limp = ReachingArm(dt);
        _sprite.SetHang(_hookAngle, _dangle, limp, Vector2.Zero, true);
        var hand = _sprite.HangGrip;
        var at = new Vector2I(Mathf.RoundToInt(_hookHand.X - hand.X), Mathf.RoundToInt(_hookHand.Y - hand.Y));
        _win.Position = SlideOntoMonitors(at, shift => _sprite.SetHang(_hookAngle, _dangle, limp, shift));
    }

    /// <summary>
    /// Flying after she let go. A hard swing throws her out past the top of the screen and she drops back in; her window stays on the
    /// monitors meanwhile (the part outside is not composed and came back as a white box) and only her picture goes up out of it.
    /// Downward it is not slid: a window that stands on the ground may reach below the screen, and she must not jump as she lands.
    /// </summary>
    void PlaceFlying()
    {
        var want = new Vector2I(Mathf.RoundToInt(_flyPos.X), Mathf.RoundToInt(_flyPos.Y));
        var actual = OverlayWindow.Keep(new Rect2I(want, _win.Size));
        actual.Y = Math.Max(actual.Y, want.Y);
        _win.Position = actual;
        _sprite.SetTumble(_hookAngle, 1f, 0f, want - actual);
    }

    float _hookHandV, _hookLastHandX, _hookLastAngle;

    void HookArrived()
    {
        var target = _hookTarget;
        var done = _hookDone;
        EndHook();
        if (!PerchOn(target, true, StowAfterHook ? () => StowThen("hook", HookRestAim, done) : done)) Fall();
    }

    /// <summary>The window she aimed at moved: the claw goes with it; if it can no longer be stood on, the claw lets go.</summary>
    void HookTargetMoved()
    {
        if (!_sensor.IsStandable(_hookTarget, PerchMinTopY) || !_sensor.TryGetBounds(_hookTarget, out var r)) { HookLetGo(); return; }
        _hookAnchor += new Vector2(r.X - _hookRect.X, r.Y - _hookRect.Y);
        _hookAnchor.X = Math.Clamp(_hookAnchor.X, r.X + 8, Math.Max(r.X + 8, r.Right - 8));
        _hookAnchor.Y = r.Y;
        _hookRect = r;
    }

    /// <summary>The claw lost its hold: in the air she falls; still standing, she lowers the device and carries on.</summary>
    void HookLetGo()
    {
        if (!_hookActive) return;
        var inAir = _hookPhase >= HookPhase.Reel;
        var out_ = _hookPhase >= HookPhase.Aim;                          // the device is in her hand
        var aim = _sprite.Rig?.Aim ?? HookRestAim;
        EndHook();
        if (inAir) { Fall(); return; }
        if (State is not (BodyState.Ground or BodyState.Perched)) return;
        var right = FacingRight;
        void Front() => Turn(right, true, () => { _pouching = false; UpdateAnimation(); ScheduleWander(); });
        if (!_sprite.Current.StartsWith("shootbody")) { UpdateAnimation(); ScheduleWander(); }      // she had not turned yet
        else if (out_) PutBack("hook", right, aim, 1f, () => { _pouching = true; Front(); });        // back into the pouch it goes
        else Front();
    }

    /// <summary>Puts the line away at once (also called for every interruption, through StopTween).</summary>
    void EndHook()
    {
        if (!_hookActive) return;
        if (_pouching)                                                   // the device was still coming out of the pouch
        {
            _tween?.Kill();
            _tween = null;
            _turning = false;
            EndPouch();
        }
        _hookActive = false;
        _hookFast = false;
        _hookDone = null;
        _hookAngle = 0f;
        _sprite.EndTumble();                                             // upright again
        _hookTarget = WindowId.None;
        _hookWin?.End();
        if (_sprite.Rig is { } rig) { rig.HookMode = false; rig.HookHeadOn = true; }
        var cut = _swingGrab;
        _swingGrab = null;
        cut?.Cut();                                                      // interrupted on the way: the thief hears that it is over
    }

    public string DebugHookSwing()
    {
        if (!DebugReady(out var why)) return why;
        if (_sprite.Rig is not { HasHook: true }) return "no claw line art";
        if (FullscreenInFront()) return "a full-screen window is in front";
        var usable = UsableRect();
        var half = _win.Size.X / 2;
        var target = CentreX < usable.Position.X + usable.Size.X / 2 ? usable.End.X - half - 40 : usable.Position.X + half + 40;
        return HookSwingTo(target)
            ? (_hookFling ? "from her window she hooks the top of the screen far to the side and is flung along the cord" : "she hooks the top of the screen, swings across and lets go")
            : $"no swing: the trip must be at least {HookSwingMinTrip} px and there must be ceiling far enough to that side";
    }

    public string DebugHookSwingAcross()
    {
        if (!DebugReady(out var why)) return why;
        if (_sprite.Rig is not { HasHook: true }) return "no claw line art";
        if (FullscreenInFront()) return "a full-screen window is in front";
        var here = UsableRect();
        var others = new List<Rect2I>();
        foreach (var s in Screens()) if (s.Position.X != here.Position.X) others.Add(s);
        if (others.Count == 0) return "only one screen";
        var to = others[GD.RandRange(0, others.Count - 1)];
        var target = to.Position.X + (int)(to.Size.X * GD.RandRange(0.3, 0.7));
        return HookSwingTo(target)
            ? (_hookFling ? "from her window she hooks the ceiling toward the other monitor and is flung along the cord" : "she hooks the top of the screen and swings over toward the other monitor")
            : "no swing: no ceiling far enough to that side, or the screen is not high enough above her raised hand";
    }

    /// <summary>
    /// Away, fast and far, by the claw line (her getaway with a stolen pointer): up onto a window in reach, or a swing from the ceiling
    /// toward the far side of her screen or over to another monitor. <paramref name="done"/> comes when she has arrived. False if no
    /// line can be shot from where she is.
    /// </summary>
    public bool HookAway(Action done)
    {
        _hookFast = true;                                                // no time to rummage: the device is out of the pouch in a blink
        var ok = HookAwayBy(done);
        if (!ok) _hookFast = false;
        return ok;
    }

    bool HookAwayBy(Action done)
    {
        if (!CanAct || _hookActive) return false;
        if (GD.Randf() < 0.4f && TryHookClimb(done)) return true;
        var here = UsableRect();
        var half = _win.Size.X / 2;
        var targets = new List<int> { CentreX < here.Position.X + here.Size.X / 2 ? here.End.X - half - 40 : here.Position.X + half + 40 };
        foreach (var s in Screens()) if (s.Position.X != here.Position.X) targets.Add(s.Position.X + (int)(s.Size.X * GD.RandRange(0.3, 0.7)));
        while (targets.Count > 0)
        {
            var i = GD.RandRange(0, targets.Count - 1);
            if (HookSwingTo(targets[i], done)) return true;
            targets.RemoveAt(i);
        }
        return TryHookClimb(done);
    }

    public string DebugHookClimb()
    {
        if (!DebugReady(out var why)) return why;
        if (_sprite.Rig is not { HasHook: true }) return "no claw line art";
        if (TryHookClimb()) return "she shoots her claw line into a window's top edge and is pulled up onto it";
        // say why, window by window (every window on the desktop that she is not standing on)
        var why2 = new List<string>();
        foreach (var id in _sensor.StandableWindows(int.MinValue))
            if (id != Perch && HookCheck(id, out _, out _, out _) is { } reason && !why2.Contains(reason)) why2.Add(reason);
        return why2.Count == 0 ? "no window to hook: there is no open window" : "no window to hook: " + string.Join("; ", why2);
    }
}
