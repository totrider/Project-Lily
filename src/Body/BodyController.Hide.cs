using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// Hiding behind a window. Her own overlay window is put just behind the window she stands on (<see cref="IDesktopSensor.PlaceBehind"/>)
/// and sinks below its top edge, so that window hides her; from there she peeks out (only her upper half above the edge, looking left
/// and right with the turn poses, then ducking back), or uses the window as a short cut: she vanishes behind it and comes out at its
/// other side or somewhere else on its top. Whatever interrupts it (grab, fall, the window going away, hiding or resizing, a full-screen
/// window coming to the front) ends the hiding first: the overlay goes back to the always-on-top layer, so she is never stuck behind.
/// </summary>
public partial class BodyController
{
    public enum HideStage { None, Sinking, Hidden, Peeking, Travelling, Emerging, Entering, Leaning, Leaving }

    /// <summary>The chance, on each wander of hers (on the ground or on a window), that she goes and hides behind a window.</summary>
    public double HideChance { get; set; } = 0.1;
    /// <summary>The quietest she stays between two hides she chose herself (seconds).</summary>
    public double HideCooldown { get; set; } = 150;
    /// <summary>When a hide ends, the chance that she travels through the window (comes out at its other side) instead of climbing out on top.</summary>
    public double HideTravelChance { get; set; } = 0.4;
    /// <summary>How long she stays hidden before each peek or the end (a range, seconds).</summary>
    public (double Min, double Max) HideSeconds { get; set; } = (2.0, 5.0);
    /// <summary>How long she looks to one side during a peek (a range, seconds).</summary>
    public (double Min, double Max) PeekHoldSeconds { get; set; } = (0.6, 1.4);

    public HideStage Hiding => _hideStage;
    public bool IsHiding => _hiding;

    bool _hiding;
    bool _hideSide;              // hiding at the side of a low window (on the ground), not behind a window she stands on
    bool _hideLeft;              // ... behind its left edge
    WindowId _hideWin;
    DesktopRect _hideRect;
    HideStage _hideStage;
    int _hideGen;
    int _hideDy;                 // 0 = standing on the edge; more = sunk behind the window
    int? _hideSlideX;            // behind the side edge of the window she stands on, and hopping out there: her absolute x
    int _hideLift;               // ... and how far the hop has lifted her
    int _peeksLeft;
    bool? _hideTravel;           // null = decide at the end
    double _lastHide = -1e9;
    Timer? _hideTimer;
    Action? _hideNext;

    /// <summary>She has gone out of sight behind a window ("hide") or is looking out from behind it ("peek").</summary>
    public event Action<string>? HideMoment;

    int FullDy => BodySprite.Headroom + 6;     // her head is below the edge
    int PeekDy => BodySprite.Headroom / 2;     // her upper half is above it

    long OverlayHandle() => DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _win.GetWindowId());

    /// <summary>A window is tall and wide enough to hide her completely (nothing of her hangs out below or at the sides).</summary>
    bool HideFits(DesktopRect r) => r.Width >= _win.Size.X && r.Height >= _win.Size.Y;

    /// <summary>The window in front is a full-screen one (a game, a video): she stays out of its way and never hides then.</summary>
    /// A maximized window is not one (it used to count, because it fills the usable part of the screen: every click on one pulled her
    /// out of a hide and she popped into view).
    bool FullscreenInFront() => _sensor.IsFullscreen(_sensor.GetForeground());

    /// <summary>
    /// The edge of a low window she hides at is in plain view: nothing in front of that window covers it, nor the space just beside it
    /// that she walks through and leans into. Otherwise going behind the window would also put her behind its neighbour (two windows
    /// side by side): she would vanish in the open and come and go with every click on either of them.
    /// </summary>
    bool SideEdgeClear(WindowId id, DesktopRect r, bool left)
    {
        var ground = UsableRect().End.Y;
        var inside = left ? r.X + 20 : r.Right - 20;
        var outside = left ? r.X - 60 : r.Right + 60;
        foreach (var y in new[] { ground - 20, ground - BodySprite.Headroom + 10 })
            if (!_sensor.IsClearInFront(id, inside, y) || !_sensor.IsClearInFront(id, outside, y)) return false;
        return true;
    }

    bool HideReady() => Time.GetTicksMsec() / 1000.0 - _lastHide >= HideCooldown;

    /// <summary>She is standing on a window: sinks behind it, then peeks / travels / climbs out. <paramref name="travel"/> forces the ending.</summary>
    bool BeginHide(bool? travel = null)
    {
        if (Asleep || State != BodyState.Perched || _hiding || _sit != null || _walking || _turning || Perch.IsNone) return false;
        if (!_sensor.IsStandable(Perch, PerchMinTopY) || !_sensor.TryGetBounds(Perch, out var rect) || !HideFits(rect)) return false;
        if (FullscreenInFront() || !_sensor.IsTopEdgeVisible(Perch, _win.Position.X + _win.Size.X / 2)) return false;
        _perchRect = rect;
        _wander.Stop();
        var gen = ++_hideGen;
        _hiding = true;
        _hideStage = HideStage.Sinking;
        _hideTravel = travel;
        _peeksLeft = travel == true ? 0 : GD.RandRange(1, 2);
        _lastHide = Time.GetTicksMsec() / 1000.0;
        _hideWin = Perch;
        _sensor.PlaceBehind(OverlayHandle(), Perch);
        TweenDy(0, FullDy, 0.35, gen, () =>
        {
            _hideStage = HideStage.Hidden;
            HideMoment?.Invoke("hide");
            HideWait(gen, HideSeconds, () => HideNext(gen));
        });
        return true;
    }

    /// <summary>Back to normal at once: always on top again, no offset. Called from <c>StopTween</c>, so every interruption ends a hide.</summary>
    void EndHide()
    {
        if (!_hiding && _hideDy == 0 && _hideSlideX == null && _hideLift == 0) return;
        _hideGen++;
        _hideTimer?.Stop();
        _hideNext = null;
        var was = _hiding;
        _hiding = false;
        _hideSide = false;
        _sprite.SetLean(0f);
        _hideStage = HideStage.None;
        _hideDy = 0;
        _hideSlideX = null;
        _hideLift = 0;
        if (was) _sensor.RestoreTopmost(OverlayHandle());
    }

    /// <summary>The window changed under her while she hides (too small now, or a full-screen window is in front): she climbs out where she is.</summary>
    void AbortHide()
    {
        if (!_hiding) return;
        _tween?.Kill();
        _tween = null;
        _sprite.SetSquash(1f, 1f);
        _turning = false;
        EndHide();
        _walking = false;
        _sprite.SetPlaybackScale(1f);
        if (State == BodyState.Perched && !Perch.IsNone) { ApplyPerchPosition(); UpdateAnimation(); ScheduleWander(); }
        else if (State == BodyState.Ground) { UpdateAnimation(); ScheduleWander(); }
    }

    void OnForegroundWhileHiding(WindowId id)
    {
        if (FullscreenInFront()) { AbortHide(); return; }
        // another window is now in front of her hiding place: behind it she would be gone altogether, so she comes out
        // (on a window's top the caller then finds her edge covered and she drops, as always)
        if (_hideSide ? !SideEdgeClear(_hideWin, _hideRect, _hideLeft) : !_sensor.IsTopEdgeVisible(_hideWin, _win.Position.X + _win.Size.X / 2)) { AbortHide(); return; }
        if (_hideStage is not (HideStage.Emerging or HideStage.Leaving)) _sensor.PlaceBehind(OverlayHandle(), _hideWin);   // z-order is re-asserted: she is never in front by accident
    }

    void TweenDy(int from, int to, double seconds, int gen, Action then)
    {
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(v =>
        {
            if (gen != _hideGen) return;
            _hideDy = (int)v;
            if (State == BodyState.Perched) ApplyPerchPosition();
        }), (float)from, (float)to, seconds).SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
        _tween.Finished += () => { if (gen == _hideGen) then(); };
    }

    void HideWait(int gen, (double Min, double Max) range, Action then)
    {
        if (_hideTimer == null)
        {
            _hideTimer = new Timer { OneShot = true };
            AddChild(_hideTimer);
            _hideTimer.Timeout += () => { var n = _hideNext; _hideNext = null; n?.Invoke(); };
        }
        _hideNext = () => { if (gen == _hideGen && _hiding) then(); };
        _hideTimer.Start(range.Min >= range.Max ? range.Min : GD.RandRange(range.Min, range.Max));
    }

    void HideNext(int gen)
    {
        if (_hideSide) { SideNext(gen); return; }
        if (_peeksLeft > 0) { _peeksLeft--; Peek(gen); return; }
        if (_hideTravel ?? GD.Randf() < HideTravelChance) Travel(gen); else Emerge(gen);
    }

    // ---- Peeking ---------------------------------------------------------------------------------

    void Peek(int gen)
    {
        _hideStage = HideStage.Peeking;
        MoveHiddenSpot();
        TweenDy(_hideDy, PeekDy, 0.4, gen, () => { HideMoment?.Invoke("peek"); Look(gen, GD.Randf() < 0.5f, GD.Randf() < 0.5f ? 2 : 1); });
    }

    /// <summary>While she is out of sight she moves to another spot along the window's top edge, so each peek comes from somewhere new.</summary>
    void MoveHiddenSpot()
    {
        var max = Math.Max(0, _perchRect.Width - _win.Size.X);
        if (max < 120) return;
        for (var i = 0; i < 8; i++)
        {
            var o = GD.RandRange(0, max);
            if (Math.Abs(o - _offsetX) < 120) continue;
            _offsetX = o;
            break;
        }
        ApplyPerchPosition();
    }

    /// <summary>Looks to one side with the turn poses, holds, turns back to the front; maybe then looks the other way.</summary>
    void Look(int gen, bool right, int looks)
    {
        if (gen != _hideGen) return;
        _sprite.Face(right);
        Turn(right, false, () => HideWait(gen, PeekHoldSeconds, () =>
            Turn(right, true, () =>
            {
                if (gen != _hideGen) return;
                if (looks > 1) { Look(gen, !right, looks - 1); return; }
                UpdateAnimation();
                HideWait(gen, (0.3, 0.7), () => Duck(gen));
            })));
    }

    void Duck(int gen) => TweenDy(_hideDy, FullDy, 0.3, gen, () =>
    {
        _hideStage = HideStage.Hidden;
        HideWait(gen, HideSeconds, () => HideNext(gen));
    });

    // ---- Coming out ------------------------------------------------------------------------------

    /// <summary>Climbs out on top of the window again and carries on as before.</summary>
    void Emerge(int gen)
    {
        _hideStage = HideStage.Emerging;
        TweenDy(_hideDy, 0, 0.45, gen, () =>
        {
            EndHide();
            if (State != BodyState.Perched) return;
            ApplyPerchPosition();
            UpdateAnimation();
            LandSquash(0.4f);
            ScheduleWander();
        });
    }

    /// <summary>When she travels through the window, the chance that she comes up elsewhere on its top instead of leaving at a side.</summary>
    public double HideTravelTopChance { get; set; } = 0.25;
    /// <summary>The hop out of the side of a window that hangs in the air: how high (px), how far past the edge (px), how long (seconds).</summary>
    public int HopOutHeight { get; set; } = 46;
    public int HopOutClear { get; set; } = 34;
    public double HopOutSeconds { get; set; } = 0.3;

    /// <summary>The window reaches down to the ground of her screen (the taskbar), so its side can be left on foot.</summary>
    bool ReachesGround(DesktopRect r, Rect2I usable) =>
        r.Bottom >= usable.End.Y - SideHideBottomSlack && r.X + r.Width / 2 >= usable.Position.X && r.X + r.Width / 2 < usable.End.X;

    /// <summary>Up where she hides behind a window's top, its side edge and the space beside it are in plain view (see <see cref="SideEdgeClear"/>).</summary>
    bool AirEdgeClear(WindowId id, DesktopRect r, bool left)
    {
        var inside = left ? r.X + 20 : r.Right - 20;
        var outside = left ? r.X - 60 : r.Right + 60;
        foreach (var y in new[] { r.Y + 20, r.Y + FullDy - 20 })
            if (!_sensor.IsClearInFront(id, inside, y) || !_sensor.IsClearInFront(id, outside, y)) return false;
        return true;
    }

    /// <summary>
    /// Fast travel: she is gone behind the window and comes out somewhere else. At a side of a window that stands on the ground she
    /// walks out along the ground; at a side of a window that hangs in the air she peeks round the edge and hops out (and drops);
    /// or she comes up elsewhere on its top.
    /// </summary>
    void Travel(int gen)
    {
        _hideStage = HideStage.Travelling;
        var usable = UsableRect();
        var w = _win.Size.X;
        var r = _perchRect;
        var maxOffset = Math.Max(0, r.Width - w);
        var onLeftHalf = _offsetX < maxOffset / 2;
        var low = ReachesGround(r, usable);
        bool Can(bool left) => (left ? r.X - w >= usable.Position.X : r.Right + w <= usable.End.X)
            && (low ? SideEdgeClear(_hideWin, r, left) : AirEdgeClear(_hideWin, r, left));
        var canLeft = Can(true);
        var canRight = Can(false);
        // the other side first, then the same side, now and then (or when there is no room at the sides) the top
        var side = -1;
        if (onLeftHalf && canRight) side = 1;
        else if (!onLeftHalf && canLeft) side = 0;
        else if (canRight) side = 1;
        else if (canLeft) side = 0;
        if (GD.Randf() < HideTravelTopChance) side = -1;
        if (side == -1)
        {
            // somewhere else on top; she is invisible while she moves
            var spots = new List<int>();
            for (var i = 0; i < 6; i++) { var o = GD.RandRange(0, maxOffset); if (Math.Abs(o - _offsetX) >= 80 || maxOffset < 160) spots.Add(o); }
            _offsetX = spots.Count > 0 ? spots[0] : _offsetX;
            ApplyPerchPosition();
            Emerge(gen);
            return;
        }
        _hideRect = r;
        _hideLeft = side == 0;
        if (low) TravelToGround(gen); else PopOut(gen);
    }

    /// <summary>
    /// Behind a window that stands on the ground she is out of sight all the way down: she is suddenly behind its side edge at ground
    /// level, and from there it is the ending of a hide at the side of a low window (maybe a lean round the corner, then she walks out).
    /// </summary>
    void TravelToGround(int gen)
    {
        Perch = WindowId.None;
        _hideSide = true;
        _hideDy = 0;
        _hideSlideX = null;
        _hideTravel = false;                                    // she has travelled: no second crossing to the other edge
        _peeksLeft = GD.Randf() < 0.5f ? 1 : 0;
        _win.Position = new Vector2I(SideHideX(_hideRect, _hideLeft), GroundY());
        SetState(BodyState.Ground);
        _hideStage = HideStage.Hidden;
        HideWait(gen, (0.3, 0.8), () => SideNext(gen));
    }

    /// <summary>
    /// Behind the side edge of a window that hangs in the air, up where she hid: she leans out round the edge for a look, pulls back,
    /// then hops out past the edge and drops to the ground.
    /// </summary>
    void PopOut(int gen)
    {
        _hideSlideX = SideHideX(_hideRect, _hideLeft);
        ApplyPerchPosition();
        UpdateAnimation();
        _hideStage = HideStage.Hidden;
        HideWait(gen, (0.3, 0.8), () =>
        {
            _hideStage = HideStage.Leaning;
            LeanOutAndBack(gen, () => HideWait(gen, (0.15, 0.4), () => HopOut(gen)));
        });
    }

    /// <summary>A short crouch, then up and out past the window's edge; at the top of the hop she starts to fall.</summary>
    void HopOut(int gen)
    {
        if (State != BodyState.Perched) return;
        _hideStage = HideStage.Leaving;
        var rect = _hideRect;
        var left = _hideLeft;
        var fromX = _win.Position.X;
        var toX = SideOutX(rect, left) + (left ? -Mathf.RoundToInt(HopOutClear * BodySprite.UiFactor) : Mathf.RoundToInt(HopOutClear * BodySprite.UiFactor));
        var restored = false;
        bool Clear(int x) => left ? x + HitRight() <= rect.X - 2 : x + HitLeft() >= rect.Right + 2;
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t => { if (gen == _hideGen) _sprite.SetSquash(1f + 0.12f * t, 1f - 0.14f * t); }), 0f, 1f, 0.12);
        _tween.TweenCallback(Callable.From(() => { if (gen == _hideGen) _sprite.Play("fall"); }));
        _tween.TweenMethod(Callable.From<float>(t =>
        {
            if (gen != _hideGen || State != BodyState.Perched) return;
            var ease = Mathf.Sin(t * Mathf.Pi / 2);             // fast off the mark, slowing to the top of the hop
            _hideSlideX = (int)Mathf.Lerp(fromX, toX, ease);
            _hideLift = (int)(HopOutHeight * BodySprite.UiFactor * ease);
            ApplyPerchPosition();
            _sprite.SetSquash(1f - 0.07f * (1f - t), 1f + 0.09f * (1f - t));
            if (!restored && Clear(_hideSlideX.Value)) { restored = true; _sensor.RestoreTopmost(OverlayHandle()); }
        }), 0f, 1f, HopOutSeconds);
        _tween.Finished += () =>
        {
            if (gen != _hideGen) return;
            Fall();                                             // out beside the window, in the air: she drops to the ground
        };
    }

    // ---- Hiding at the side of a low window ------------------------------------------------------------
    // A window that reaches down to the taskbar: she walks up to its left or right edge on the ground, steps behind it (her window goes
    // behind it in the z-order) and stays upright behind the edge; then she leans out around the corner (her whole front-facing body turns
    // about her soles), pulls back, and finally walks out at the same edge or, behind the window, comes out at the other one.

    /// <summary>The chance, on each ground wander, that she goes to hide at the side of a window that reaches down to the taskbar.</summary>
    public double SideHideChance { get; set; } = 0.1;
    /// <summary>How far above the bottom of her screen a window's lower edge may end and still count as reaching the taskbar (px).</summary>
    public int SideHideBottomSlack { get; set; } = 14;
    /// <summary>How far she leans out (radians, a range).</summary>
    public (float Min, float Max) LeanAngle { get; set; } = (0.14f, 0.52f);
    /// <summary>How strongly the lean prefers small angles: the draw is raised to this power (1 = even; 2 = mostly subtle, now and then far).</summary>
    public float LeanBias { get; set; } = 2f;

    public float Lean => _sprite.Lean;

    static float HitLeft() { var m = float.MaxValue; foreach (var p in BodySprite.Hitbox) m = Math.Min(m, p.X); return m; }
    static float HitRight() { var m = float.MinValue; foreach (var p in BodySprite.Hitbox) m = Math.Max(m, p.X); return m; }

    /// <summary>Window x at which her body is entirely behind the window's left or right edge.</summary>
    int SideHideX(DesktopRect r, bool left) => left ? (int)Math.Round(r.X + 8 - HitLeft()) : (int)Math.Round(r.Right - 8 - HitRight());

    /// <summary>Window x at which her body is entirely outside the window, past its left or right edge.</summary>
    int SideOutX(DesktopRect r, bool left) => left ? (int)Math.Round(r.X - 6 - HitRight()) : (int)Math.Round(r.Right + 6 - HitLeft());

    bool SideRoom(DesktopRect r, bool left, Rect2I usable) => left ? r.X - 110 >= usable.Position.X : r.Right + 110 <= usable.End.X;

    /// <summary>Picks a low window on her screen, walks to its nearest edge and steps behind it. False if there is none.</summary>
    bool TryStartSideHide(bool? travel = null)
    {
        if (Asleep || State != BodyState.Ground || _hiding || _jumping || _shooting || FullscreenInFront()) return false;
        var usable = UsableRect();
        var ground = usable.End.Y;
        var width = HitRight() - HitLeft();
        var options = new List<(WindowId Id, DesktopRect Rect, bool Left)>();
        foreach (var id in _sensor.StandableWindows(-100000))
        {
            if (!_sensor.TryGetBounds(id, out var r)) continue;
            if (r.Bottom < ground - SideHideBottomSlack || r.Y > ground - BodySprite.Headroom - 10) continue;     // must reach the taskbar and be taller than she is
            if (r.Width < width + 60 || r.X + r.Width / 2 < usable.Position.X || r.X + r.Width / 2 >= usable.End.X) continue;
            var left = CentreX < r.X + r.Width / 2;
            if (SideRoom(r, left, usable) && SideEdgeClear(id, r, left)) options.Add((id, r, left));
        }
        if (options.Count == 0) return false;
        var (win, rect, atLeft) = options[GD.RandRange(0, options.Count - 1)];
        _wander.Stop();
        var gen = ++_hideGen;
        _hiding = true;
        _hideSide = true;
        _hideStage = HideStage.Entering;
        _hideWin = win;
        _hideRect = rect;
        _hideLeft = atLeft;
        _hideTravel = travel;
        _peeksLeft = travel == true ? 0 : GD.RandRange(1, 2);
        _lastHide = Time.GetTicksMsec() / 1000.0;
        var hideX = SideHideX(rect, atLeft);
        var from = _win.Position.X;
        var placed = false;
        bool Behind(int x) => atLeft ? x + HitRight() >= rect.X : x + HitLeft() <= rect.Right;     // her body reaches the edge she hides behind
        void Place() { if (!placed) { placed = true; _sensor.PlaceBehind(OverlayHandle(), win); } }
        void Entered()
        {
            if (gen != _hideGen || State != BodyState.Ground) return;
            Place();
            _win.Position = new Vector2I(hideX, _win.Position.Y);
            _hideStage = HideStage.Hidden;
            UpdateAnimation();
            HideMoment?.Invoke("hide");
            HideWait(gen, HideSeconds, () => SideNext(gen));
        }
        void WalkIn(int start)
        {
            if (Math.Abs(hideX - start) < 4) { Entered(); return; }
            WalkWithTurn(hideX > start, start, hideX, usable.Position.X - _win.Size.X, usable.End.X, x =>
            {
                if (gen != _hideGen || State != BodyState.Ground) return;
                _win.Position = new Vector2I(x, _win.Position.Y);
                if (Behind(x)) Place();
            }, Entered);
        }
        // Standing in front of the window (overlapping it): she first walks out past the edge, then comes back in from the side and
        // steps behind it, instead of appearing behind it.
        if (from + HitRight() > rect.X && from + HitLeft() < rect.Right)
        {
            var outX = SideOutX(rect, atLeft);
            WalkWithTurn(outX > from, from, outX, usable.Position.X - _win.Size.X, usable.End.X, x =>
            {
                if (gen != _hideGen || State != BodyState.Ground) return;
                _win.Position = new Vector2I(x, _win.Position.Y);
            }, () =>
            {
                if (gen != _hideGen || State != BodyState.Ground) return;
                WalkIn(_win.Position.X);
            });
            return true;
        }
        WalkIn(from);
        return true;
    }

    void SideNext(int gen)
    {
        if (gen != _hideGen) return;
        if (_peeksLeft > 0) { _peeksLeft--; SideLean(gen); return; }
        var usable = UsableRect();
        var otherEdge = !_hideLeft;
        var canCross = SideRoom(_hideRect, otherEdge, usable) && _hideRect.Width >= (HitRight() - HitLeft()) + 160;
        if (canCross && (_hideTravel ?? GD.Randf() < HideTravelChance)) { SideTravel(gen); return; }
        SideLeave(gen);
    }

    /// <summary>Leans out around the edge, holds, and pulls back behind it.</summary>
    void SideLean(int gen)
    {
        _hideStage = HideStage.Leaning;
        LeanOutAndBack(gen, () =>
        {
            _hideStage = HideStage.Hidden;
            HideWait(gen, HideSeconds, () => SideNext(gen));
        });
    }

    /// <summary>The lean itself, round the edge <c>_hideLeft</c> of <c>_hideRect</c>: out, hold, back, then <paramref name="then"/>.</summary>
    void LeanOutAndBack(int gen, Action then)
    {
        HideMoment?.Invoke("peek");
        // never less than it takes to show (half of) the eye nearest the edge
        var edge = BodySprite.FrameX(_hideLeft ? _hideRect.X - _win.Position.X : _hideRect.Right - _win.Position.X);
        var lo = Math.Min(Math.Max(LeanAngle.Min, _sprite.MinLeanForEye(_hideLeft, edge) + 0.02f), BodySprite.MaxLean - 0.04f);
        var hi = Math.Min(BodySprite.MaxLean, Math.Max(lo + 0.06f, LeanAngle.Max));
        var angle = (lo + (hi - lo) * Mathf.Pow(GD.Randf(), LeanBias)) * (_hideLeft ? 1f : -1f);      // positive = head to the left
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(a => { if (gen == _hideGen) _sprite.SetLean(a); }), 0f, angle, 0.5)
            .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
        _tween.Finished += () =>
        {
            if (gen != _hideGen) return;
            HideWait(gen, PeekHoldSeconds, () =>
            {
                _tween?.Kill();
                _tween = CreateTween();
                _tween.TweenMethod(Callable.From<float>(a => { if (gen == _hideGen) _sprite.SetLean(a); }), angle, 0f, 0.4)
                    .SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
                _tween.Finished += () => { if (gen == _hideGen) then(); };
            });
        };
    }

    /// <summary>Behind the window she is out of sight: she is suddenly at its other edge, and leaves from there.</summary>
    void SideTravel(int gen)
    {
        _hideStage = HideStage.Travelling;
        _hideLeft = !_hideLeft;
        _win.Position = new Vector2I(SideHideX(_hideRect, _hideLeft), _win.Position.Y);
        SideLeave(gen);
    }

    /// <summary>Walks out past the edge she hides behind; once she is clear of the window she is always on top again.</summary>
    void SideLeave(int gen)
    {
        _hideStage = HideStage.Leaving;
        var rect = _hideRect;
        var left = _hideLeft;
        var outX = SideOutX(rect, left);
        var from = _win.Position.X;
        var usable = UsableRect();
        var restored = false;
        bool Clear(int x) => left ? x + HitRight() <= rect.X - 2 : x + HitLeft() >= rect.Right + 2;
        WalkWithTurn(outX > from, from, outX, usable.Position.X - _win.Size.X, usable.End.X, x =>
        {
            if (gen != _hideGen || State != BodyState.Ground) return;
            _win.Position = new Vector2I(x, _win.Position.Y);
            if (!restored && Clear(x)) { restored = true; _sensor.RestoreTopmost(OverlayHandle()); }
        }, () =>
        {
            if (gen != _hideGen) return;
            EndHide();
            if (State == BodyState.Ground) { UpdateAnimation(); ScheduleWander(); }
        });
    }

    string DebugSideCore(bool travel)
    {
        if (!DebugReady(out var why)) return why;
        if (State == BodyState.Perched) { Fall(); return "she is on a window: she climbs down first, press again"; }
        if (State != BodyState.Ground) return $"she is busy ({State})";
        return TryStartSideHide(travel)
            ? (travel ? "she walks behind a low window, leans out and comes out at its other edge" : "she walks to a low window, steps behind its edge and leans out")
            : "no low window to hide at (it must reach down to the taskbar, be taller than her and leave room beside it)";
    }

    public string DebugHideSide() => DebugSideCore(false);
    public string DebugHideSideTravel() => DebugSideCore(true);

    // ---- Debug ---------------------------------------------------------------------------------------

    string DebugHideCore(bool travel)
    {
        if (!DebugReady(out var why)) return why;
        if (State == BodyState.Ground)
        {
            return TryStartClimb(1f, () => BeginHide(travel), HideFits)
                ? $"she walks to a window, climbs it and hides ({(travel ? "then goes through it" : "peeks")})"
                : "no window she can hide behind within reach (it must be at least as big as her window)";
        }
        if (State != BodyState.Perched) return $"she is busy ({State})";
        return BeginHide(travel) ? (travel ? "she hides and comes out at a side: on foot if the window stands on the ground, else a peek round the edge and a hop out" : "she hides behind the window and peeks") : "she cannot hide behind this window (too small, covered or a full-screen window in front)";
    }

    public string DebugHidePeek() => DebugHideCore(false);
    public string DebugHideTravel() => DebugHideCore(true);
}
