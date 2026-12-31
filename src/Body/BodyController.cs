﻿﻿﻿﻿using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// Moves Lily's window: perched on another window's top edge, falling, or carried by the mouse.
/// Driven by desktop events and tweens; nothing here polls.
/// </summary>
public partial class BodyController : Node
{
    public enum BodyState { Ground, Hopping, Perched, Falling, Carried }

    const double HopSeconds = 0.35;
    // Her motion is tuned for 2 screen pixels per art pixel; at another size (BodySprite.UiFactor) distances and speeds follow it.
    static float K => BodySprite.UiFactor;
    static float HopHeight => 40f * K;
    static float FallGravity => 3000f * K;  // px/s^2
    static float WalkSpeed => 70f * K;      // px/s

    /// <summary>
    /// Lowest top-edge position she can stand on: she must fit above the edge inside the usable screen, or she would walk
    /// around partly cut off (this also rules out maximized windows).
    /// </summary>
    int PerchMinTopY => UsableRect().Position.Y + BodySprite.Headroom;

    public BodyState State { get; private set; } = BodyState.Ground;
    public WindowId Perch { get; private set; }
    public bool WanderEnabled { get; set; } = true;

    Window _win = null!;
    IDesktopSensor _sensor = null!;
    BodySprite _sprite = null!;
    DesktopRect _perchRect;
    int _offsetX;
    Tween? _tween;
    bool _walking;
    Timer _wander = null!;
    Vector2I _grab;              // where she was taken hold of (window px, before the leap to the pointer)
    float _grabT;                // 0..1: how far her gripping hand has come to the pointer
    int _grabStyle = 1;

    /// <summary>Where her gripping hand is in the window for the current way of hanging on.</summary>
    public Vector2I CurrentGrip { get; private set; }

    /// <summary>Where the pointer is on the desktop. The quiet self-test replaces it, so the real mouse is never used.</summary>
    public Func<Vector2I> Pointer { get; set; } = DisplayServer.MouseGetPosition;

    /// <summary>The part of the screen she lives on (its bottom is the ground). The quiet self-test replaces it.</summary>
    public Func<Rect2I> UsableRect { get => _usable; set => _usableRaw = value; }

    /// <summary>Every screen's usable area (without the taskbar). The quiet self-test replaces it with made-up screens.</summary>
    /// <remarks>
    /// Both hand out the areas with the ground applied: where a full-screen program hides the taskbar, the area reaches down to
    /// the monitor's bottom edge (BodyController.Ground.cs). What is set here is the area as the system reports it.
    /// </remarks>
    public Func<IReadOnlyList<Rect2I>> Screens { get => _screens; set => _screensRaw = value; }

    public BodyController()
    {
        _usableRaw = ScreenUnderHer;
        _usable = () => WithGround(_usableRaw());
        _screens = ScreensWithGround;
    }

    /// <summary>The screen she is standing on: the one that holds the middle of her window (the nearest one if she is between two).</summary>
    Rect2I ScreenUnderHer()
    {
        var screens = _screensRaw();
        if (_win == null || screens.Count == 0) return DisplayServer.ScreenGetUsableRect(DisplayServer.WindowGetCurrentScreen());
        return ScreenAtX(_win.Position.X + _win.Size.X / 2, screens);
    }

    Rect2I ScreenAtX(int x) => ScreenAtX(x, Screens());

    static Rect2I ScreenAtX(int x, IReadOnlyList<Rect2I> screens)
    {
        var best = default(Rect2I);
        var bestDistance = int.MaxValue;
        foreach (var r in screens)
        {
            var d = x < r.Position.X ? r.Position.X - x : x >= r.End.X ? x - r.End.X + 1 : 0;
            if (d < bestDistance) { best = r; bestDistance = d; }
        }
        return best;
    }

    public void Setup(Window win, IDesktopSensor sensor, BodySprite sprite)
    {
        _win = win;
        _sensor = sensor;
        _sprite = sprite;

        _wander = new Timer { OneShot = true };
        AddChild(_wander);
        _wander.Timeout += OnWanderTimeout;
        SetProcess(false);
        _sitTimer = new Timer { OneShot = true };
        AddChild(_sitTimer);
        _sitTimer.Timeout += StandUp;

        _sensor.WindowMoved += OnWindowMoved;
        _sensor.WindowGone += OnWindowGone;
        _sensor.ForegroundChanged += OnForegroundChanged;
        _sprite.GuiInput += OnSpriteInput;
        RefreshGround(quiet: true);
    }

    // ---- Perching ----------------------------------------------------------------------------

    public bool PerchOn(WindowId id, bool animate = true, Action? landed = null)
    {
        if (!_sensor.IsStandable(id, PerchMinTopY) || !_sensor.TryGetBounds(id, out var rect)) return false;
        StopTween();
        _wander.Stop();
        Perch = id;
        _perchRect = rect;
        _offsetX = PerchOffset(_win.Position.X - rect.X, rect);

        if (!animate) { ApplyPerchPosition(); EnterPerched(); landed?.Invoke(); return true; }

        SetState(BodyState.Hopping);
        var start = _win.Position;
        _sprite.Face(PerchPosition().X >= start.X);
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t =>
        {
            var end = PerchPosition(); // read live, so a moving perch is followed
            var p = new Vector2(Mathf.Lerp(start.X, end.X, t), Mathf.Lerp(start.Y, end.Y, t) - Mathf.Sin(t * Mathf.Pi) * HopHeight);
            _win.Position = new Vector2I((int)p.X, (int)p.Y);
            var st = Mathf.Abs(Mathf.Cos(t * Mathf.Pi));
            _sprite.SetSquash(1f - 0.07f * st, 1f + 0.09f * st);
        }), 0f, 1f, HopSeconds);
        _tween.Finished += () => { ApplyPerchPosition(); EnterPerched(); LandSquash(0.8f); landed?.Invoke(); };
        return true;
    }

    /// <summary>
    /// Her window's x on an edge, measured from the edge's left end: kept on the edge; on an edge narrower than her window
    /// (a short ledge) she stands in its middle, her window reaching past both ends.
    /// </summary>
    int PerchOffset(int wanted, DesktopRect rect) =>
        rect.Width >= _win.Size.X ? Math.Clamp(wanted, 0, rect.Width - _win.Size.X) : (rect.Width - _win.Size.X) / 2;

    Vector2I PerchPosition() => new((_hideSlideX ?? _perchRect.X + _offsetX) + (int)MathF.Round(_glide.X), _perchRect.Y - BodySprite.FeetY + _hideDy - _hideLift + (int)MathF.Round(_glide.Y));

    /// <summary>
    /// How far her window still lags behind where her perch now is: when the edge she stands on moves (a panel was resized, a
    /// window was moved), she eases over instead of snapping. Eased to nothing in <see cref="GlideStep"/>.
    /// </summary>
    Vector2 _glide;
    const float GlideSeconds = 0.12f;             // time constant of the ease: most of a jump is covered in about a third of a second

    void GlideStep(double delta)
    {
        _glide *= MathF.Exp(-(float)delta / GlideSeconds);
        if (_glide.LengthSquared() < 0.25f || State != BodyState.Perched) _glide = Vector2.Zero;
        if (State == BodyState.Perched && !Perch.IsNone) ApplyPerchPosition();
    }

    void ApplyPerchPosition() => _win.Position = PerchPosition();

    void SetState(BodyState state)
    {
        State = state;
        UpdateAnimation();
    }

    void UpdateAnimation()
    {
        if (_turning && State is BodyState.Ground or BodyState.Perched) return;     // the turn frame is showing
        if (_covering || _sledFlat != null) return;                                                     // holding a shield up, or riding one
        if (_jumping || _shooting || _hookActive || _pouching || _digging || _wielding || _diving || _cooking || _fishing || _tending || _huntPose) return;                                         // the jump holds her side pose; the shot plays its own animations
        if (_sit != null && State is BodyState.Perched or BodyState.Ground) return;                    // sitting (or getting up): the sit animations are showing
        if (_nap != NapPhase.None && State == BodyState.Ground) return;                                // napping: the nap animations are showing
        _sprite.Play(State switch
        {
            BodyState.Carried => _sprite.HasAnimation($"grab{_grabStyle}_start") ? $"grab{_grabStyle}_start" : "carried",
            BodyState.Falling or BodyState.Hopping => "fall",
            _ => _walking ? WalkAnimation() : "idle",
        });
    }

    /// <summary>The side-view walk. The pouch is on her right hip, so the right-facing walk is the one that draws it.</summary>
    string WalkAnimation() => WalkAnimationFor(_sprite.WantsRight);

    string WalkAnimationFor(bool right)
    {
        if (_sillyWalk && _sprite.HasAnimation("silly_side")) return right && _sprite.HasAnimation("sillyp_side") ? "sillyp_side" : "silly_side";
        if (right && _sprite.HasAnimation("walkp_side")) return "walkp_side";
        return _sprite.HasAnimation("walk_side") ? "walk_side" : "walk";
    }

    // ---- Turning ------------------------------------------------------------------------------

    /// <summary>Playback speed of the turn (1 = as drawn; the self-test slows it down to be able to watch it).</summary>
    public float TurnSpeed { get; set; } = 1f;

    bool _turning;

    /// <summary>
    /// Plays the turn (front to side, or backwards, side to front) through its three-quarter poses, then calls
    /// <paramref name="then"/>. Without turn art, or if she is picked up or falls meanwhile, <paramref name="then"/> is
    /// not called with her off her feet.
    /// </summary>
    void Turn(bool right, bool back, Action then)
    {
        var anim = right ? "turn_r" : "turn_l";
        if (!_sprite.HasAnimation(anim)) { then(); return; }
        _turning = true;
        _sprite.PlayOnce(anim, back, () =>
        {
            if (!_turning) return;
            _turning = false;
            if (Asleep || State is not (BodyState.Ground or BodyState.Perched)) { UpdateAnimation(); return; }
            then();
        }, TurnSpeed);
    }

    // ---- Sitting ------------------------------------------------------------------------------

    /// <summary>Chance that a pause on a window's edge becomes a sit (instead of a walk).</summary>
    public double SitChance { get; set; } = 0.5;

    /// <summary>How long she stays seated, in seconds (a range). Short values are used by the self-test.</summary>
    public (double Min, double Max) SitSeconds { get; set; } = (20.0, 60.0);

    /// <summary>"A" or "B" while she is sitting down, seated or getting up; null while standing.</summary>
    public string? Sitting => _sit;

    string? _sit;
    Timer _sitTimer = null!;

    /// <summary>Chance that a pause on the ground becomes a sit on the taskbar (only where a taskbar is showing under her).</summary>
    public double TaskbarSitChance { get; set; } = 0.06;

    /// <summary>The lowest taskbar (px) worth sitting on: on a thinner one nearly all of her legs would be off the screen.</summary>
    public int TaskbarSitMinHeight { get; set; } = 24;

    /// <summary>True if she could sit where she stands: on a window's top edge, or on the taskbar (her legs hang down in front of it).</summary>
    bool CanSitHere => State == BodyState.Perched
        || IdleOnGround && !_chaseActive && !_leapActive && TaskbarUnderHer >= TaskbarSitMinHeight && _win.Position.Y == GroundY();

    /// <summary>
    /// Sits on the window's top edge, or on the taskbar: hops up, lands with her legs hanging down its front, then idles there.
    /// On the taskbar her feet may hang past the bottom of the monitor; they are simply cut off there.
    /// </summary>
    public bool SitDown(string? variant = null)
    {
        if (!CanSitHere || _sit != null || _walking || _turning || _hiding) return false;
        var on = State;
        variant ??= GD.Randf() < 0.5f ? "A" : "B";
        if (!_sprite.HasAnimation($"sit{variant}_down") || !_sprite.HasAnimation($"sit{variant}")) return false;
        _wander.Stop();
        _sit = variant;
        StayInFrontOfTaskbar();
        _sprite.PlayOnce($"sit{variant}_down", false, () =>
        {
            if (_sit != variant || State != on) return;
            _sprite.Play($"sit{variant}");
            _sitTimer.Start(GD.RandRange(SitSeconds.Min, SitSeconds.Max) * LeanOf("sit_length"));
            SatDown?.Invoke();
        }, SitSpeed);
        return true;
    }

    /// <summary>Playback speed of sitting down and getting up (1 = as drawn; the self-test speeds it up).</summary>
    public float SitSpeed { get; set; } = 1f;

    /// <summary>Gets up (the sit-down played backwards), then goes back to idling and wandering.</summary>
    public void StandUp()
    {
        if (_sit == null) return;
        var variant = _sit;
        EndNibble();
        _sitTimer.Stop();
        SitEnded?.Invoke();
        _sprite.PlayOnce($"sit{variant}_down", true, () =>
        {
            if (_sit != variant) return;
            _sit = null;
            if (State is BodyState.Perched or BodyState.Ground) { UpdateAnimation(); ScheduleWander(); }
        }, SitSpeed);
    }

    /// <summary>She is seated (the sit-down has played) / she starts to get up, or the sit was cut short.</summary>
    public event Action? SatDown;
    public event Action? SitEnded;

    /// <summary>Gives her a face (see <see cref="BodySprite.SetFace"/>); null or "normal" = her own.</summary>
    public bool ShowFace(string? name, float seconds = 0f) => _sprite.SetFace(name, seconds);

    /// <summary>The face that is set ("" = her own).</summary>
    public string FaceName => _sprite.FaceName;

    /// <summary>Turns her eyes: "l", "ur", ... (the art's look_* eyes), "" = straight ahead. Shows when no face is set.</summary>
    public bool LookAt(string direction) => _sprite.SetGaze(direction);

    /// <summary>Where her eyes are turned ("" = straight ahead).</summary>
    public string Gaze => _sprite.Gaze;

    /// <summary>About where her eyes are on the desktop while she stands.</summary>
    public Vector2I EyePoint => _win.Position + new Vector2I(_win.Size.X / 2, BodySprite.FeetY - EyeHeight);

    /// <summary>Her eyes above her soles, in screen pixels (eye row 40, ground row 126, pixel size 2).</summary>
    public static int EyeHeight => Mathf.RoundToInt(172 * K);

    void CancelSit()
    {
        EndNibble();
        if (_sit != null) SitEnded?.Invoke();
        _sit = null;
        _sitTimer?.Stop();
    }

    void EnterPerched()
    {
        SetState(BodyState.Perched);
        if (WanderEnabled) ScheduleWander();
    }

    // ---- Falling -----------------------------------------------------------------------------

    public void Fall()
    {
        if (State == BodyState.Falling || State == BodyState.Carried) return;
        StopTween();
        _wander.Stop();
        Perch = WindowId.None;
        SetState(BodyState.Falling);

        var groundY = GroundY();
        var fromY = _win.Position.Y;
        var x = _win.Position.X;
        var distance = Math.Max(0, groundY - fromY);
        var seconds = Math.Max(0.05, Math.Sqrt(2.0 * distance / FallGravity));

        _tween = CreateTween().SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
        _tween.TweenMethod(Callable.From<float>(y => _win.Position = new Vector2I(x, (int)y)), (float)fromY, (float)groundY, seconds);
        _tween.Finished += () =>
        {
            var dropped = _dropDone;
            _dropDone = null;
            StartOnGround();
            LandSquash(1f);
            Landed?.Invoke();
            dropped?.Invoke(true);
        };
    }

    Action<bool>? _dropDone;

    /// <summary>
    /// She steps off the window she stands on and drops to the ground. <paramref name="done"/> gets true when she has landed, false
    /// if something cut the fall short (she was picked up, hidden...). False if she is not standing on a window, free to act.
    /// </summary>
    public bool DropDown(Action<bool> done)
    {
        if (State != BodyState.Perched || !CanAct) return false;
        Fall();
        if (State != BodyState.Falling) return false;
        _dropDone = done;
        return true;
    }

    /// <summary>A fall has ended and she is standing on the ground.</summary>
    public event Action? Landed;

    int GroundY() => UsableRect().End.Y - BodySprite.FeetY;

    /// <summary>
    /// The ground under a window whose middle is at <paramref name="centreX"/>. Screens can have different heights: near a border
    /// the ground slopes smoothly from one screen's level toward the other's (halfway at the border itself), so she walks across
    /// instead of popping up or down.
    /// </summary>
    int GroundYAt(int centreX) => ScreenAtX(centreX).End.Y - BodySprite.FeetY;

    // ---- Squash and stretch ------------------------------------------------------------------

    Tween? _squashTween;

    /// <summary>Lands with a squash that settles back: <paramref name="strength"/> 1 is a hard landing, less is a soft one.</summary>
    void LandSquash(float strength)
    {
        _squashTween?.Kill();
        _squashTween = CreateTween();
        _squashTween.TweenMethod(Callable.From<float>(t => _sprite.SetSquash(1f + 0.18f * strength * t, 1f - 0.22f * strength * t)), 0f, 1f, 0.07);
        _squashTween.TweenMethod(Callable.From<float>(t => _sprite.SetSquash(1f + 0.18f * strength * (1 - t), 1f - 0.22f * strength * (1 - t))), 0f, 1f, 0.2)
            .SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
        _squashTween.Finished += () => _sprite.SetSquash(1f, 1f);
    }

    // ---- Desktop events ----------------------------------------------------------------------

    void OnWindowMoved(WindowId id)
    {
        if (_sunk.Count > 0 || _sensor.IsFullscreen(id)) RefreshGround();        // a window went full-screen, or one stopped being it
        if (_hiding && _hideSide && id == _hideWin) { AbortHide(); return; }      // the window she hides at was moved or resized
        if (_hookActive && id == _hookTarget) { HookTargetMoved(); return; }                // the window her claw line is aimed at
        if (Asleep || Perch.IsNone) return;
        if (id != Perch) { CheckPerchCovered(id); return; }
        if (!_sensor.IsStandable(id, PerchMinTopY) || !_sensor.TryGetBounds(id, out var rect)) { Fall(); return; }
        var before = PerchPosition();
        _perchRect = rect;
        _offsetX = PerchOffset(_offsetX, rect);
        if (_hiding && !HideFits(rect)) { AbortHide(); return; }   // shrunk: it no longer hides her
        if (State == BodyState.Perched)
        {
            if (!_hiding)
            {
                _glide += before - PerchPosition();            // she stays where she was drawn and eases over from there
                if (_glide.LengthSquared() > 400f * 400f) _glide = Vector2.Zero;   // a far jump (another screen) is not eased
                if (_glide != Vector2.Zero) SetProcess(true);
            }
            ApplyPerchPosition();
        }
    }

    /// <summary>The window she stands on is hidden behind another one at her feet: she would wander underneath it, so she drops.</summary>
    void CheckPerchCovered(WindowId other)
    {
        if (State != BodyState.Perched || !_sensor.TryGetBounds(other, out var r)) return;
        var x = _win.Position.X + _win.Size.X / 2;
        if (x < r.X || x >= r.Right || _perchRect.Y + 3 < r.Y || _perchRect.Y + 3 >= r.Bottom) return;   // cheap test first
        if (!_sensor.IsTopEdgeVisible(Perch, x)) Fall();
    }

    void OnWindowGone(WindowId id)
    {
        if (_sunk.Count > 0) RefreshGround();
        if (!Asleep && _hiding && _hideSide && id == _hideWin) { AbortHide(); return; }
        if (_hookActive && id == _hookTarget) { HookLetGo(); return; }
        if (!Asleep && id == Perch && !Perch.IsNone) Fall();
    }

    /// <summary>
    /// Opt-in ("Visit the window in front"): when a window comes to the front she may hop onto it. Off by default; by default she just
    /// roams (wanders along the bottom of the screen, between monitors, and climbs windows now and then on her own).
    /// </summary>
    public bool FollowActiveWindows { get; set; }
    /// <summary>Even when on, the chance that she visits a window that comes to the front.</summary>
    public double FollowChance { get; set; } = 0.25;
    /// <summary>Even when on, the quietest she stays between two visits (seconds).</summary>
    public double FollowCooldown { get; set; } = 90;
    double _lastFollow = -1e9;

    void OnForegroundChanged(WindowId id)
    {
        RefreshGround();                                      // first: a fall below lands on the ground as it is now
        StayInFrontOfTaskbar();
        if (Asleep || State is BodyState.Carried or BodyState.Falling) return;
        if (_hiding) { OnForegroundWhileHiding(id); if (_hiding) return; }
        if (id == Perch) return;
        var now = Time.GetTicksMsec() / 1000.0;
        if (StayingNear) { if (State == BodyState.Perched) CheckPerchCovered(id); return; }
        if (FollowActiveWindows && !OffLimits(id) && now - _lastFollow >= FollowCooldown && GD.Randf() < FollowChance && PerchOn(id)) { _lastFollow = now; return; }
        if (State == BodyState.Perched) CheckPerchCovered(id);   // a window that came to the front may now cover hers
        else ClearTheFrontWindow();
    }

    // ---- Wandering ---------------------------------------------------------------------------

    /// <summary>Seconds between wanders (a range). Short values are used by the --fastwander test option.</summary>
    public (double Min, double Max) WanderPause { get; set; } = (3.0, 7.0);

    void ScheduleWander()
    {
        if (HeldStill) { _wanderHeld = true; return; }         // her menu is open: when it closes she goes on
        if (WanderEnabled && !Asleep && !Listening && WalksOddly) _wander.Start(GD.RandRange(OddPause.Min, OddPause.Max));
        else if (WanderEnabled && !Asleep && !Listening) _wander.Start(GD.RandRange(WanderPause.Min, WanderPause.Max) * LeanOf("pause"));
    }

    /// <summary>Turns wandering on or off while she is running ("Stay put"). A walk in progress is finished first.</summary>
    public void SetWandering(bool enabled)
    {
        WanderEnabled = enabled;
        if (!enabled) _wander.Stop();
        else if (State is BodyState.Ground or BodyState.Perched && !_walking) ScheduleWander();
    }

    // ---- Off switch --------------------------------------------------------------------------

    /// <summary>True while she is switched off (hidden): nothing moves and desktop events are ignored.</summary>
    public bool Asleep { get; private set; }

    public void Sleep()
    {
        if (Asleep) return;
        StopTween();
        _wander.Stop();
        Asleep = true;
    }

    /// <summary>Switched on again: she stands on the ground where she is.</summary>
    public void Wake()
    {
        if (!Asleep) return;
        Asleep = false;
        Perch = WindowId.None;
        _win.Position = new Vector2I(_win.Position.X, GroundY());
        StartOnGround();
    }

    /// <summary>Stand on the ground (the bottom of the screen) and wander there when nothing is worth perching on.</summary>
    public void StartOnGround()
    {
        SetState(BodyState.Ground);
        if (SettleOnMovedGround()) return;
        if (WanderEnabled) ScheduleWander();
    }

    /// <summary>True while she has something on her mind that the caller runs: a pause brings nothing of her own then.</summary>
    public Func<bool>? Occupied { get; set; }

    void OnWanderTimeout()
    {
        WanderOn();
        _strolling = _walking || _turning;
    }

    /// <summary>The walk she is in was her own idea (roaming), so it may simply be stopped.</summary>
    bool _strolling;

    void WanderOn()
    {
        if (_planting || InScene || Occupied?.Invoke() == true) { ScheduleWander(); return; }       // (a stroll would leave the crop hanging in the air)
        if (StayingNear) { WanderNear(); return; }
        if (State == BodyState.Ground) { WanderOnGround(); return; }
        if (State != BodyState.Perched || _sit != null || _hiding) return;
        if (GD.Randf() < Odds("leave", LeaveChance)) { Took("leave"); Fall(); return; }
        if (GD.Randf() < Odds("hide", HideChance) && HideReady() && BeginHide() && Took("hide")) return;      // she does not stay on a window for ever
        if (GD.Randf() < Odds("sit", SitChance) && SitDown() && Took("sit")) return;
        if (CookOnPause() && Took("cook")) return;
        if ((PropOnPause() || CubeOnPause() || WieldOnPause()) && Took("prop")) return;
        if (StaysPut() || _perchRect.Width <= _win.Size.X) { ScheduleWander(); return; }    // (a short ledge: nowhere to stroll)
        Took("stroll");
        var maxX = Math.Max(0, _perchRect.Width - _win.Size.X);
        var target = GD.RandRange(0, maxX);
        var from = _offsetX;
        if (target == from) { ScheduleWander(); return; }
        WalkWithTurn(target > from, from, target, 0, maxX, x =>
        {
            _offsetX = x;
            if (State == BodyState.Perched) ApplyPerchPosition();
        });
    }

    // ---- Climbing windows and crossing monitors, on her own ---------------------------------

    /// <summary>The chance on each ground wander that she walks to a window and hops up onto it.</summary>
    public double ClimbChance { get; set; } = 0.3;
    /// <summary>
    /// The chance that she jumps over to another screen starts at 0 and grows by a random amount between <see cref="ScreenHopStep"/>
    /// on each ground wander (with more than one screen), so crossings come gradually; after a crossing it starts again at 0.
    /// </summary>
    public double ScreenHopPressure { get; set; }
    public (double Min, double Max) ScreenHopStep { get; set; } = (0.03, 0.15);
    public const double JumpSeconds = 0.7;
    /// <summary>The chance on each wander that she hops down from the window she is on.</summary>
    public double LeaveChance { get; set; } = 0.12;
    /// <summary>The highest top edge (px above the ground) she tries to climb to.</summary>
    public int ClimbReach { get; set; } = 600;

    /// <summary>Picks a window with a free top edge within reach, walks to it and hops up. False if there is none.</summary>
    bool TryStartClimb(float speed = 1f, Action? done = null, Func<DesktopRect, bool>? fits = null, int? reach = null)
    {
        var usable = UsableRect();
        var options = new List<(WindowId Id, int X)>();
        foreach (var id in _sensor.StandableWindows(PerchMinTopY))
        {
            if (!_sensor.TryGetBounds(id, out var r) || usable.End.Y - r.Y > (reach ?? ClimbReach) || r.Right <= usable.Position.X || r.X >= usable.End.X) continue;
            if (OffLimits(id) || (fits != null && !fits(r))) continue;   // her trap is there, or out of reach or off this screen
            var x = Math.Clamp(r.X + GD.RandRange(0, Math.Max(0, r.Width - _win.Size.X)), usable.Position.X, usable.End.X - _win.Size.X);
            if (_sensor.IsTopEdgeVisible(id, x + _win.Size.X / 2)) options.Add((id, x));
        }
        if (options.Count == 0) return false;
        var (target, tx) = options[GD.RandRange(0, options.Count - 1)];
        var from = _win.Position.X;
        if (Math.Abs(tx - from) < 30) { ClimbOn(target, done); return true; }
        WalkWithTurn(tx > from, from, tx, usable.Position.X, usable.End.X - _win.Size.X, x =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
        }, () => ClimbOn(target, done), speed: speed);
        return true;
    }

    /// <summary>She has walked to the foot of the window: if it is still there and still free, she hops up.</summary>
    void ClimbOn(WindowId id, Action? done = null)
    {
        if (Asleep || State != BodyState.Ground) return;
        if (!_sensor.IsTopEdgeVisible(id, _win.Position.X + _win.Size.X / 2)) return;
        PerchOn(id, true, done);
    }

    /// <summary>Walks to the edge of the screen, crouches and jumps over to another screen (squashing and stretching on the way).</summary>
    bool TryCrossScreens(Rect2I? onto = null, float speed = 1f, Action? done = null, Func<bool>? giveUp = null)
    {
        var gaveUp = false;
        // asked on every step of the run-up: dropping the crossing leaves her walking, and the caller decides what she does next
        bool GiveUp()
        {
            if (gaveUp) return true;
            if (giveUp == null || !giveUp()) return false;
            gaveUp = true;
            Callable.From(() =>
            {
                if (Asleep || State != BodyState.Ground) return;
                done?.Invoke();
                if (IdleOnGround && !_chaseActive && !_leapActive && _walking) AbortWalk();      // nothing took over: she stands still
            }).CallDeferred();
            return true;
        }
        var screens = Screens();
        var here = UsableRect();
        var others = new List<Rect2I>();
        foreach (var s in screens) if (s.Position.X != here.Position.X && s.Size.X > _win.Size.X + 160) others.Add(s);
        if (others.Count == 0) return false;
        var to = onto is { } chosen && others.Contains(chosen) ? chosen : others[GD.RandRange(0, others.Count - 1)];
        var right = to.Position.X > here.Position.X;
        var half = _win.Size.X / 2;
        var room = half + 30;                                  // her whole window stays on the screen until the leap (nothing is cut off)
        var takeoffCentre = right ? here.End.X - room : here.Position.X + room;
        var landCentre = right ? to.Position.X + room + GD.RandRange(100, 300) : to.End.X - room - GD.RandRange(100, 300);
        var landing = new Vector2I(landCentre - half, GroundYAt(landCentre));
        var from = _win.Position.X;
        var tx = takeoffCentre - half;
        if (Math.Abs(tx - from) < 60)
        {
            // already at the edge: no room for a run-up, so she first walks a little way back from it, then tries again
            var back = right ? -1 : 1;
            var to2 = Math.Clamp(from + back * 160, here.Position.X, here.End.X - _win.Size.X);
            if (Math.Abs(to2 - from) < 60) return false;
            WalkWithTurn(back > 0, from, to2, here.Position.X, here.End.X - _win.Size.X, x =>
            {
                if (GiveUp()) return;
                if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
            }, () => { _wander.Stop(); if (!gaveUp && !Asleep && State == BodyState.Ground) TryCrossScreens(onto, speed, done, giveUp); }, speed: speed);
            return true;
        }
        var minX = int.MaxValue;
        var maxX = int.MinValue;
        foreach (var s in screens) { minX = Math.Min(minX, s.Position.X); maxX = Math.Max(maxX, s.End.X); }
        WalkWithTurn(tx > from, from, tx, minX, maxX - _win.Size.X, x =>
        {
            if (GiveUp()) return;
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
        }, () => { if (!gaveUp && !Asleep && State == BodyState.Ground) Jump(landing, done); }, endInSide: true, speed: speed);
        return true;
    }

    /// <summary>Crouch, spring up stretched, fly along an arc, land with a squash.</summary>
    bool _jumping;

    void Jump(Vector2I landing, Action? done = null)
    {
        StopTween();
        _wander.Stop();
        var start = _win.Position;
        var right = landing.X >= start.X;
        _jumping = true;                                     // she stays in the side pose she walked in (frozen mid-stride) for the whole jump
        _sprite.Face(right);
        _sprite.Freeze();
        var height = 110f + Math.Max(0, start.Y - landing.Y) * 0.6f;
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t => _sprite.SetSquash(1f + 0.16f * t, 1f - 0.24f * t)), 0f, 1f, 0.22)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
        _tween.TweenCallback(Callable.From(() => SetState(BodyState.Hopping)));
        _tween.TweenMethod(Callable.From<float>(t =>
        {
            var p = new Vector2(Mathf.Lerp(start.X, landing.X, t), Mathf.Lerp(start.Y, landing.Y, t) - Mathf.Sin(t * Mathf.Pi) * height);
            _win.Position = new Vector2I((int)p.X, (int)p.Y);
            var st = Mathf.Abs(Mathf.Cos(t * Mathf.Pi));                       // stretched just after take-off and just before landing
            var launch = Mathf.Min(1f, t / 0.12f);                              // spring out of the crouch
            _sprite.SetSquash(Mathf.Lerp(1.16f, 1f - 0.10f * st, launch), Mathf.Lerp(0.76f, 1f + 0.16f * st, launch));
        }), 0f, 1f, JumpSeconds);
        _tween.Finished += () =>
        {
            _win.Position = landing;
            _jumping = false;
            StartOnGround();
            Turn(right, true, UpdateAnimation);              // she turns back to the front smoothly after landing
            LandSquash(1f);
            done?.Invoke();
        };
    }

    // ---- Debug triggers (the debug menu): each does one behaviour now, ignoring the dice; the answer says what happened ----

    /// <summary>Stops whatever she is doing on the ground or on a window, so a debug action can start cleanly.</summary>
    bool DebugReady(out string why)
    {
        why = "";
        if (Asleep) { why = "she is hidden"; return false; }
        if (State is BodyState.Carried or BodyState.Falling or BodyState.Hopping) { why = $"she is busy ({State})"; return false; }
        if (_shooting || _leapActive || _tumbleActive || _jumping || _chaseActive || _hookActive || _pouching) { why = "she is in the middle of something (shooting, leaping, chasing or tumbling): try again in a moment"; return false; }
        StopTween();
        if (State == BodyState.Perched && !Perch.IsNone) ApplyPerchPosition();   // a hide in progress ended: back on the edge
        UpdateAnimation();
        return true;
    }

    public string DebugJumpToOtherScreen()
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Ground) { Fall(); return "she is on a window: she climbs down first, press again"; }
        if (Screens().Count < 2) return "only one screen";
        return TryCrossScreens() ? "she walks to the screen edge and jumps across" : "no run-up room at the edge: press again";
    }

    public string DebugClimb()
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Ground) return "she is already on a window";
        // a debug climb ignores the usual reach (windows high above the ground are climbed too, she just hops); what it still needs is room
        // above the window's top edge for her and a top edge that nothing covers
        return TryStartClimb(1f, null, null, int.MaxValue) ? "she walks to a window and climbs it" : $"no window to climb: it needs about {BodySprite.Headroom} px free above its top edge, a top edge nothing covers, and to be on her screen"; 
    }

    public string DebugLeaveWindow()
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Perched) return "she is not on a window";
        Fall();
        return "she hops down";
    }

    public string DebugSit()
    {
        if (!DebugReady(out var why)) return why;
        if (State != BodyState.Perched && TaskbarUnderHer <= 0) return "she must be on a window, or on the ground with a taskbar showing under her";
        if (State == BodyState.Perched) return SitDown() ? "she sits down" : "she cannot sit here";
        var walks = SeatWalks;
        if (!SitOnTaskbar()) return TaskbarSeat(CentreX) == null ? "no stretch of the taskbar is clear of icons (or it is not known yet): she stays up" : "she cannot sit here";
        return SeatWalks > walks ? "she walks to a clear stretch of the taskbar and sits down there" : "she sits down on the taskbar";
    }

    public string DebugVisitFrontWindow()
    {
        if (!DebugReady(out var why)) return why;
        return PerchOn(_sensor.GetForeground()) ? "she hops onto the window in front" : "the window in front cannot be stood on";
    }

    public string DebugWander()
    {
        if (!DebugReady(out var why)) return why;
        _wander.Stop();
        if (State == BodyState.Ground) { WanderOnGround(); return "she wanders"; }
        OnWanderTimeout();
        return "she wanders on the window";
    }

    public string DebugDrop()
    {
        if (Asleep) return "she is hidden";
        if (State is BodyState.Carried) return "she is being held";
        StopTween();
        _win.Position = new Vector2I(_win.Position.X, Math.Max(UsableRect().Position.Y, GroundY() - 500));
        Perch = WindowId.None;
        Fall();
        return "she falls from a height (and squashes on landing)";
    }

    // ---- Mischief with the pointer (the Brain decides when; these are only the moves) -----------------------------------

    /// <summary>True when she stands on the ground doing nothing: the only time she may go after the pointer.</summary>
    /// <summary>On the ground and free to go: standing, or roaming (a roaming walk is simply cut short). Not while jumping or being carried.</summary>
    public bool IdleOnGround => !Asleep && !_covering && !Listening && !HeldStill && !Napping && State == BodyState.Ground && !_jumping && !_shooting && !_hiding && !_hookActive && !_pouching && !_digging && !_wielding && !_propping && !_holing && !_diving && !_cooking && !_fishing && !_hunting && !_planting && !_targeting && !InScene;

    /// <summary>Free to do something to the pointer: on the ground or standing/sitting on a window (not jumping, falling, carried or hidden).</summary>
    public bool CanAct => !Asleep && !_covering && !Listening && !HeldStill && !Napping && State is BodyState.Ground or BodyState.Perched && !_jumping && !_shooting && !_hiding && !_hookActive && !_pouching && !_digging && !_wielding && !_propping && !_holing && !_diving && !_cooking && !_fishing && !_hunting && !_planting && !_targeting && !InScene;

    /// <summary>The usable width of her screen, and her window's width, for choosing where to walk.</summary>
    public int WindowWidth => _win.Size.X;
    public int CentreX => _win.Position.X + _win.Size.X / 2;
    public bool FacingRight { get; private set; } = true;

    /// <summary>Where her visible hand is on the desktop: the walk's own arm swing while she walks, her front hand otherwise.</summary>
    public Vector2 HandPoint => _sprite.TryGetHand(out var h) ? (Vector2)_win.Position + h : (Vector2)FrontHand;

    /// <summary>The same place inside her window, and the window's own place: what she holds goes along with the window exactly.</summary>
    public Vector2 HandInWindow => HandPoint - (Vector2)_win.Position;
    public Vector2 WindowAt => _win.Position;
    /// <summary>
    /// The pose, if her hand moves smoothly in it (on the claw line, tumbling), so that what she holds can sit in it exactly; "" in the
    /// drawn animations, whose hand jumps from frame to frame.
    /// </summary>
    public string SmoothHandPose => _hookActive || _tumbleActive || _tossing ? _sprite.Current : "";

    /// <summary>Called on every frame while set, after she has moved (she carries the pointer: it follows her hand). The frame callback runs only while it is set.</summary>
    public Action<float>? CarryUpdate
    {
        get => _carryUpdate;
        set { _carryUpdate = value; if (value != null) SetProcess(true); }
    }
    Action<float>? _carryUpdate;
    /// <summary>Where her front hand is on the desktop (about chest height, ahead of her): the pointer she steals is held here.</summary>
    public Vector2I FrontHand => new(CentreX + (FacingRight ? 1 : -1) * (_win.Size.X / 5), _win.Position.Y + BodySprite.FeetY * 6 / 10);

    /// <summary>
    /// Walks along the ground until the window's centre is at <paramref name="centreX"/> (kept on her screen). <paramref name="each"/> gets
    /// her centre x on every step; <paramref name="arrived"/> comes when she stops, unless <see cref="AbortWalk"/> cut it short.
    /// She stays in her side view (no turn to the front) so what she carries stays in front of her.
    /// </summary>
    public bool WalkOnGround(int centreX, Action<int>? each, Action? arrived, bool endInSide = false, float speed = 1f)
    {
        if (State != BodyState.Ground || Asleep) return false;
        var usable = UsableRect();
        var half = _win.Size.X / 2;
        var from = _win.Position.X;
        var to = Math.Clamp(centreX - half, usable.Position.X, usable.End.X - _win.Size.X);
        if (Math.Abs(to - from) < 6) { arrived?.Invoke(); return true; }
        FacingRight = to > from;
        _wander.Stop();
        WalkWithTurn(FacingRight, from, to, usable.Position.X, usable.End.X - _win.Size.X, x =>
        {
            if (State != BodyState.Ground) return;
            _win.Position = new Vector2I(x, _win.Position.Y);
            each?.Invoke(x + half);
        }, arrived, endInSide, speed);
        return true;
    }

    /// <summary>
    /// How much faster the walk plays when she moves at <paramref name="speed"/> times her walking speed: the steps quicken by
    /// <see cref="HurryCadence"/> of the extra speed. 1 = as much as the speed (her feet do not slide); less = slower steps that slide
    /// (0.3 was tried and looked far too slow).
    /// </summary>
    public float HurryCadence { get; set; } = 1f;
    float Cadence(float speed) => speed <= 1f ? speed : 1f + (speed - 1f) * HurryCadence;

    // chasing: she walks toward a target that may move (the pointer), re-aiming on every frame

    bool _chaseActive;
    Func<int> _chaseTarget = () => 0;
    Action<int>? _chaseEach;
    Action<bool>? _chaseDone;
    double _chaseLeft, _chaseWithin;
    bool _chaseEndInSide;
    float _chaseSpeed = 1f;
    double _chaseCarry;

    /// <summary>
    /// Walks along the ground toward <paramref name="target"/> (a desktop x, asked again every frame, so a moving target is followed)
    /// until her centre is within <paramref name="within"/> of it. <paramref name="done"/> gets true on arrival and false if she gave up
    /// after <paramref name="seconds"/> or was interrupted. A walk she was already in is cut short and carried on without a new turn.
    /// Needs the frame callback, which is on only while this runs.
    /// </summary>
    public bool Chase(Func<int> target, double within, double seconds, Action<int>? each, Action<bool>? done, bool endInSide, float speed = 1f)
    {
        if (!IdleOnGround) return false;
        var wasWalking = _walking && !_turning && _sprite.IsSideAnimation;
        StopTween();
        _wander.Stop();
        _chaseTarget = target; _chaseEach = each; _chaseDone = done;
        _chaseWithin = within; _chaseLeft = seconds; _chaseEndInSide = endInSide; _chaseSpeed = speed;
        _sprite.SetPlaybackScale(Cadence(speed));
        _chaseCarry = 0;
        _chaseActive = true;
        var right = target() > CentreX;
        FacingRight = right;
        _sprite.Face(right);
        if (wasWalking) { _walking = true; UpdateAnimation(); }
        else Turn(right, false, () => { _walking = true; _sprite.PlayFrom(WalkAnimation(), _sprite.TurnFrame(WalkAnimation())); });
        SetProcess(true);
        return true;
    }

    void ChaseStep(double delta)
    {
        if (State != BodyState.Ground || Asleep) { EndChase(false); return; }
        if (_turning) return;
        var dt = Math.Clamp(delta, 0.001, 0.05);
        _chaseLeft -= dt;
        var usable = UsableRect();
        var half = _win.Size.X / 2;
        var goal = Math.Clamp(_chaseTarget(), usable.Position.X + half, usable.End.X - half);
        var dx = goal - CentreX;
        if (Math.Abs(dx) <= _chaseWithin) { EndChase(true); return; }
        if (_chaseLeft <= 0) { EndChase(false); return; }
        var right = dx > 0;
        if (right != FacingRight)
        {
            FacingRight = right;
            _chaseCarry = 0;
            _sprite.Face(right);
            if (_walking) UpdateAnimation();                  // the pouch is only drawn when she faces right: swap the walk
        }
        var v = _sprite.SpeedOf("walk_side", WalkSpeed) * _chaseSpeed;
        // whole pixels only, but the fraction is kept for the next frame: rounding each frame on its own made her move a full pixel
        // per frame on a fast monitor (7 ms frames), i.e. at the monitor's rate instead of her own speed
        _chaseCarry += Math.Sign(dx) * Math.Min(Math.Abs(dx), v * dt);
        var step = (int)Math.Truncate(_chaseCarry);
        _chaseCarry -= step;
        _win.Position = new Vector2I(_win.Position.X + step, _win.Position.Y);
        _chaseEach?.Invoke(CentreX);
    }

    void EndChase(bool arrived)
    {
        _chaseActive = false;
        _sprite.SetPlaybackScale(1f);
        var done = _chaseDone;
        _chaseDone = null; _chaseEach = null;
        if (_chaseEndInSide && arrived) { done?.Invoke(true); return; }     // still in her side pose: the next move carries on from it
        _walking = false;
        if (_sprite.HasAnimation(FacingRight ? "turn_r" : "turn_l") && arrived)
            Turn(FacingRight, true, () => { UpdateAnimation(); ScheduleWander(); done?.Invoke(true); });
        else { UpdateAnimation(); ScheduleWander(); done?.Invoke(arrived); }
    }

    // ---- Leaping at the pointer -------------------------------------------------------------

    /// <summary>The speed she flies toward the pointer (px/s), how close her hands must get to grab it, and how long she keeps steering.</summary>
    public float LeapSpeed { get; set; } = 1500f;
    public float GrabRadius { get; set; } = 30f;
    public double LeapSteerSeconds { get; set; } = 1.2;
    public float LeapGravity { get; set; } = 2600f;

    enum LeapPhase { Crouch, Steer, Fly, Hang }
    bool _leapActive;
    LeapPhase _leapPhase;
    double _leapT;
    Vector2 _leapPos, _leapVel;
    Vector2I _leapHand;
    float _leapStartDist;
    Func<Vector2I> _leapPointer = () => Vector2I.Zero;
    Action<Vector2I>? _leapHanging;
    Action<bool, bool>? _leapDone;

    /// <summary>
    /// She crouches and springs toward the pointer, steering her hands at it (her position eases toward it) until they are within
    /// <see cref="GrabRadius"/>: then she holds on (the hang-on pose) and falls with it, <paramref name="hanging"/> getting the grip point on
    /// every frame. If the pointer gets away (too far, or she has steered too long) she misses: she keeps flying with the speed she had,
    /// stopped at the edge of the monitors, until gravity brings her down on the ground or a window.
    /// <paramref name="finished"/>(grabbed, onGround) comes when she has landed; onGround is false when she came down on a window.
    /// </summary>
    public bool Leap(Func<Vector2I> pointer, Action<Vector2I> hanging, Action<bool, bool> finished)
    {
        if (!CanAct || !_sprite.TryGetAnchor("grab1_start", out var hand)) return false;
        var air = _airVel;                                               // out of the flight after a swing: no crouch, and the speed she has
        StopTween();
        _wander.Stop();
        if (State == BodyState.Perched) { Perch = WindowId.None; SetState(BodyState.Ground); }      // she leaps off her window
        _jumping = true;
        _leapActive = true;
        _leapPhase = LeapPhase.Crouch;
        _leapT = 0;
        _leapPos = _win.Position;
        _leapVel = Vector2.Zero;
        _leapHand = hand;
        _leapPointer = pointer; _leapHanging = hanging; _leapDone = finished;
        if (air is { } speed)
        {
            _leapVel = speed;
            LeapOff();
        }
        SetProcess(true);
        SpecialMove?.Invoke("pounce");
        return true;
    }

    /// <summary>
    /// A leap that something cut short (she was picked up, hidden, sent somewhere else) still tells its caller that it is over and
    /// that she holds nothing: otherwise the thief would wait for a landing that never comes, with the pointer watch left on.
    /// </summary>
    void CutLeap()
    {
        if (!_leapActive) return;
        _leapActive = false;
        var done = _leapDone;
        _leapDone = null;
        done?.Invoke(false, false);
    }

    void LeapOff()
    {
        _sprite.Play("grab1_start");
        _sprite.SetSquash(1f, 1f);
        _leapPhase = LeapPhase.Steer;
        _leapT = 0;
        _leapStartDist = (_leapPointer() - (Vector2I)(_leapPos + (Vector2)_leapHand)).Length();
    }

    void LeapStep(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.05);
        if (State != BodyState.Ground || Asleep) { _jumping = false; CutLeap(); return; }
        if (_leapPhase == LeapPhase.Crouch)
        {
            _leapT += dt;
            var c = (float)Math.Min(1.0, _leapT / 0.14);
            _sprite.SetSquash(1f + 0.14f * c, 1f - 0.2f * c);
            if (c >= 1f) LeapOff();
            return;
        }
        var grabbed = _leapPhase == LeapPhase.Hang;
        if (_leapPhase == LeapPhase.Steer)
        {
            _leapT += dt;
            var d = (Vector2)_leapPointer() - (_leapPos + (Vector2)_leapHand);
            var dist = d.Length();
            if (dist <= GrabRadius * K) { _leapPhase = LeapPhase.Hang; _leapVel *= 0.25f; grabbed = true; }
            else if (_leapT > LeapSteerSeconds || dist > _leapStartDist + 300f) _leapPhase = LeapPhase.Fly;     // it got away: no more steering
            else
            {
                var desired = d / dist * LeapSpeed * K;
                _leapVel = _leapVel.Lerp(desired, 1f - Mathf.Exp(-dt * 9f));
                _leapPos += _leapVel * dt;
            }
        }
        if (_leapPhase is LeapPhase.Fly or LeapPhase.Hang)
        {
            var prevFeet = _leapPos.Y + BodySprite.FeetY;
            _leapVel.Y += LeapGravity * K * dt;
            if (_leapPhase == LeapPhase.Hang) _leapVel.X *= Mathf.Exp(-dt * 3f);
            _leapPos += _leapVel * dt;
            // the edge of the monitors stops her sideways and upward
            var screens = Screens();
            if (screens.Count > 0)
            {
                var minX = int.MaxValue; var maxX = int.MinValue; var minY = int.MaxValue;
                foreach (var sc in screens) { minX = Math.Min(minX, sc.Position.X); maxX = Math.Max(maxX, sc.End.X); minY = Math.Min(minY, sc.Position.Y); }
                if (_leapPos.X < minX) { _leapPos.X = minX; _leapVel.X = Math.Max(0f, _leapVel.X) * 0.2f; }
                if (_leapPos.X > maxX - _win.Size.X) { _leapPos.X = maxX - _win.Size.X; _leapVel.X = Math.Min(0f, _leapVel.X) * 0.2f; }
                if (_leapPos.Y < minY) { _leapPos.Y = minY; _leapVel.Y = Math.Max(0f, _leapVel.Y) * 0.2f; }
            }
            // landing: a window's top edge she passes on the way down, or the ground
            var centre = (int)_leapPos.X + _win.Size.X / 2;
            var feet = _leapPos.Y + BodySprite.FeetY;
            WindowId onto = WindowId.None;
            if (_leapVel.Y > 0)
            {
                var below = _sensor.FindPerchBelow(centre, (int)prevFeet, PerchMinTopY);
                if (!below.IsNone && _sensor.TryGetBounds(below, out var r) && feet >= r.Y) onto = below;
            }
            var groundY = GroundYAt(centre);
            var onGround = onto.IsNone && _leapPos.Y >= groundY && _leapVel.Y > 0;
            if (!onto.IsNone || onGround)
            {
                _leapActive = false;
                _jumping = false;
                _win.Position = new Vector2I((int)_leapPos.X, onGround ? groundY : (int)_leapPos.Y);
                _leapHanging?.Invoke(new Vector2I(_win.Position.X + _leapHand.X, _win.Position.Y + _leapHand.Y));
                var done = _leapDone;
                _leapDone = null;
                if (onGround) { SetState(BodyState.Ground); LandSquash(1f); }
                else
                {
                    SetState(BodyState.Ground);
                    if (PerchOn(onto, false)) LandSquash(0.8f);
                    else { done?.Invoke(false, false); Fall(); return; }      // the edge is gone after all: she lets go and drops to the ground
                }
                done?.Invoke(grabbed, onGround);
                return;
            }
        }
        _win.Position = new Vector2I((int)_leapPos.X, (int)_leapPos.Y);
        if (_leapPhase == LeapPhase.Hang) _leapHanging?.Invoke(new Vector2I(_win.Position.X + _leapHand.X, _win.Position.Y + _leapHand.Y));
        // stretched in the air along her flight
        _sprite.SetSquash(1f - 0.05f, 1f + 0.08f);
    }

    // ---- Shooting the bow ---------------------------------------------------------------------

    bool _shooting;

    /// <summary>Where the arrow's head is while she aims (desktop pixels): the arrow is launched from here.</summary>
    public Vector2 ArrowOrigin => (Vector2)_win.Position + _sprite.RigArrowTipInWindow();
    /// <summary>Her bow hand while she aims (desktop pixels): a cord to an arrow starts here.</summary>
    public Vector2 BowGrip => (Vector2)_win.Position + (_sprite.Rig is { } r ? _sprite.RigPointInWindow(r.Grip) : Vector2.Zero);
    /// <summary>True from the moment she reaches for the bow until she faces the front again.</summary>
    public bool Shooting => _shooting;
    int _shot;

    /// <summary>The kind of arrow the next shot uses (an id of the bow rig's arrows; it shows on the string while she draws).</summary>
    public string ArrowKind { get; set; } = "plain";
    /// <summary>The bow's parts: the flying arrow uses the same pictures as the one on the string.</summary>
    public BowRig? Bow => _sprite.Rig;

    public double DrawSeconds { get; set; } = 0.7;
    public double AimHoldSeconds { get; set; } = 0.4;

    /// <summary>
    /// She turns to face <paramref name="target"/> (asked again every frame, so she keeps aiming at a pointer that moves: the side view is
    /// mirrored to point at it, and her bow arm turns about her shoulder to its elevation), draws the string back and holds the aim;
    /// <paramref name="fire"/> is called as she lets go (the arrow is the caller's), then the string snaps forward, she lowers the bow and
    /// turns back to the front, and <paramref name="done"/> is called. False if she has no bow art. <paramref name="again"/> is asked after each
    /// arrow: true = she nocks another one straight away (the bow stays out). The bow comes out of her pouch before the first arrow and
    /// goes back in after the last (BodyController.Pouch.cs). <paramref name="hold"/> is asked after each arrow, before
    /// <paramref name="again"/>: true = she is not finished with that arrow (it is on a cord) and keeps the bow up, still aiming
    /// at the target, until the action it was given is called.
    /// </summary>
    public bool Shoot(Func<Vector2> target, Action fire, Action? done, Func<bool>? again = null, Func<Action, bool>? hold = null)
    {
        if (!CanAct || _sprite.Rig is not { Loaded: true } rig || !_sprite.HasAnimation("shootbody_side")) return false;
        StopTween();
        _wander.Stop();
        _shooting = true;
        var shot = ++_shot;
        var shownRight = target().X > CentreX;
        float Elevation()
        {
            var t = target();
            var shoulder = (Vector2)_win.Position + rig.Front.Position + rig.Front.Scale * rig.NearShoulder;
            var elev = Mathf.Atan2(shoulder.Y - t.Y, Math.Max(1f, Math.Abs(t.X - shoulder.X)));
            return Mathf.Clamp(elev, Mathf.DegToRad(-75f), Mathf.DegToRad(80f));
        }
        void Pose()
        {
            var right = target().X > CentreX;
            if (right != shownRight || !_sprite.Current.StartsWith("shootbody"))
            {
                shownRight = right;
                FacingRight = right;
                _sprite.Face(right);
                _sprite.Play(ShootBody(right));
            }
            rig.Aim = Elevation();
            rig.Update();
        }
        var first = true;
        void Loose()
        {
            if (!_shooting) return;
            rig.PouchMode = false;                                       // the bow is out: the rig aims from here on
            var back = first ? 0f : rig.HandBack;                        // where the last shot left her draw hand
            first = false;
            rig.ArrowOn = false; rig.ArrowKind = ArrowKind; rig.Pull = 0; rig.HandBack = 0;
            Pose();
            var full = rig.DrawLength;
            _tween = CreateTween();
            NockArrow(_tween, rig, Pose, back);                          // each arrow comes out of the pouch, onto the string
            _tween.TweenMethod(Callable.From<float>(f => { Pose(); rig.Pull = rig.HandBack = f * full; rig.Update(); }), 0f, 1f, DrawSeconds)
                .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
            _tween.TweenMethod(Callable.From<float>(_ => Pose()), 0f, 1f, AimHoldSeconds);          // holds the aim, still following the pointer
            _tween.TweenCallback(Callable.From(() => { fire(); rig.ArrowOn = false; rig.Pull = -2f; rig.HandBack = full + 3f; rig.Update(); }));
            _tween.TweenMethod(Callable.From<float>(f => { rig.Pull = Mathf.Lerp(-2f, 0f, f); rig.HandBack = Mathf.Lerp(full + 3f, 4f, f); rig.Update(); }), 0f, 1f, 0.3);
            void After()
            {
                if (again != null && again()) { Loose(); return; }           // another arrow: the bow stays out
                var right = shownRight;
                // (she counts as shooting until she faces the front again: nothing else starts while the bow goes back in)
                PutBack("bow", right, rig.Aim, HurryBow ? HookGetawayDraw : 1f, () => Turn(right, true, () => { _shooting = false; UpdateAnimation(); ScheduleWander(); done?.Invoke(); }));
            }
            _tween.Finished += () =>
            {
                var waiting = false;
                void Resume()
                {
                    if (!waiting || !_shooting || shot != _shot) return;     // (she was interrupted meanwhile: nothing to go on with)
                    waiting = false;
                    _tween?.Kill();
                    After();
                }
                if (hold != null && _shooting && (waiting = true) && hold(Resume))
                {
                    // the arrow is on a cord: bow up, following the pointer, for as long as the caller needs (it ends it in time)
                    _tween = CreateTween();
                    _tween.TweenMethod(Callable.From<float>(_ => Pose()), 0f, 1f, 60.0);
                    _tween.Finished += Resume;
                    return;
                }
                waiting = false;
                After();
            };
        }
        // the bow comes out of her pouch first (she turns to the side, reaches in, pulls it out), and goes back in afterwards
        TakeOut("bow", shownRight, Elevation, 1f, Loose);
        return true;
    }

    /// <summary>The still side body without arms that the arm rig is laid over. The pouch is on her right hip: only the right-facing one shows it.</summary>
    string ShootBody(bool right) => right && _sprite.HasAnimation("shootbodyp_side") ? "shootbodyp_side" : "shootbody_side";

    /// <summary>The bow goes back into the pouch in a blink: she is about to run off with the pointer. Set by the caller, for as long as it holds it.</summary>
    public bool HurryBow { get; set; }

    public bool IsChasing => _chaseActive;

    /// <summary>For the motion recorder: her state and what is driving her right now.</summary>
    public string DebugState => $"{State}	{(FacingRight ? "R" : "L")}	{(_walking ? "walk " : "")}{(_turning ? "turn " : "")}{(_chaseActive ? "chase " : "")}{(_leapActive ? "leap " : "")}{(_jumping ? "jump " : "")}{(_hookActive ? "hook " : "")}{(_digging ? "dig " : "")}{(_tumbleActive ? "tumble " : "")}{(_tween != null && _tween.IsValid() && _tween.IsRunning() ? "tween " : "")}{(_wander.IsStopped() ? "" : "wander-timer ")}";

    /// <summary>Runs (at <paramref name="speed"/> times her walk) to another monitor and jumps over; <paramref name="onto"/> picks the monitor (null: any other).</summary>
    /// <paramref name="giveUp"/> is asked on every step of the run to the edge: true = she drops the crossing there and <paramref name="done"/>
    /// comes at once (what she was after came to her side). A walk she was in is cut short.
    public bool CrossToScreen(Rect2I? onto, float speed, Action done, Func<bool>? giveUp = null)
    {
        if (!IdleOnGround) return false;
        StopTween();
        _wander.Stop();
        if (TryCrossScreens(onto, speed, done, giveUp)) return true;
        UpdateAnimation();
        ScheduleWander();
        return false;
    }

    /// <summary>Runs to a window in reach and hops up onto it.</summary>
    public bool RunToWindow(float speed, Action done)
    {
        if (!IdleOnGround) return false;
        StopTween();
        _wander.Stop();
        if (TryStartClimb(speed, done)) return true;
        UpdateAnimation();
        ScheduleWander();
        return false;
    }

    /// <summary>Stops whatever walk she is in and stands on the ground (the user took the pointer back, or she was picked up).</summary>
    public void AbortWalk()
    {
        if (State != BodyState.Ground) return;
        StopTween();
        UpdateAnimation();
        ScheduleWander();
    }

    /// <summary>A little hop in place (squash, spring, land): she pokes at something.</summary>
    public void Bounce() => LandSquash(1f);

    // ---- Keeping clear of the text fields ---------------------------------------------------------------

    /// <summary>
    /// She cannot see text fields, but they are almost always at the bottom-centre of the window you are working in (chat boxes, editors, the
    /// browser's address bar being the exception), and her roaming strip runs along the bottom of the screen. So while the front window
    /// reaches down to the bottom of her screen she keeps out of its middle: she stays around it, in the side parts, or goes elsewhere.
    /// </summary>
    public bool KeepClearOfFrontWindow { get; set; } = true;
    /// <summary>The middle part of the window's width that she avoids (a fraction), and how close (px) to the window's bottom edge counts as "reaching down".</summary>
    public float KeepClearMiddle { get; set; } = 0.6f;
    public int KeepClearReach { get; set; } = 160;

    /// <summary>The span of desktop x (her centre) she should stay out of on her screen right now, or null.</summary>
    public (int From, int To)? KeepClearSpan()
    {
        if (!KeepClearOfFrontWindow) return null;
        var fg = _sensor.GetForeground();
        if (fg.IsNone || !_sensor.TryGetBounds(fg, out var b)) return null;
        var usable = UsableRect();
        if (b.Right <= usable.Position.X || b.X >= usable.End.X || b.Width < 500) return null;
        if (b.Bottom < usable.End.Y - KeepClearReach) return null;                         // it does not come down to where she walks
        var margin = b.Width * (1f - KeepClearMiddle) / 2f;
        var from = (int)(b.X + margin) - 40;
        var to = (int)(b.Right - margin) + 40;
        return (from, to);
    }

    /// <summary>The nearest centre outside <paramref name="span"/> that fits on her screen, or the given centre if none does.</summary>
    int OutsideSpan(int centre, (int From, int To) span)
    {
        var usable = UsableRect();
        var half = _win.Size.X / 2;
        var left = span.From - half / 2;
        var right = span.To + half / 2;
        var fitsLeft = left >= usable.Position.X + half;
        var fitsRight = right <= usable.End.X - half;
        if (centre <= span.From || centre >= span.To) return centre;
        if (fitsLeft && (!fitsRight || centre - left <= right - centre)) return left;
        if (fitsRight) return right;
        return centre;
    }

    /// <summary>The front window changed: if she is standing in its middle, she strolls out of it.</summary>
    void ClearTheFrontWindow()
    {
        if (!IdleOnGround || _walking || _turning || _sit != null || KeepClearSpan() is not { } span) return;
        var c = CentreX;
        if (c <= span.From || c >= span.To) return;
        var to = OutsideSpan(c, span);
        if (to == c) return;
        _wander.Stop();
        var usable = UsableRect();
        var half = _win.Size.X / 2;
        WalkWithTurn(to > c, _win.Position.X, to - half, usable.Position.X, usable.End.X - _win.Size.X, x =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
        });
    }

    void WanderOnGround()
    {
        if (_hiding || SettleOnMovedGround()) return;
        if (HuntResumes()) return;
        if (StrollOddly()) return;
        if (PlantOnPause()) return;
        if (GD.Randf() < Odds("sit", TaskbarSitChance) && SitOnTaskbar() && Took("sit")) return;
        if (NapOnPause() && Took("nap")) return;
        if (DigDue && GD.Randf() < Odds("dig", DigChance * DigBoost) && DigOnWander!() && Took("dig")) return;
        if (DiveDue && GD.Randf() < Odds("dive", DiveChance) && DiveOnWander!() && Took("dive")) return;
        if (FishOnPause() && Took("fish")) return;
        if (HuntOnPause() && Took("hunt")) return;
        if (TargetOnPause() && Took("prop")) return;
        if (CookOnPause() && Took("cook")) return;
        if ((PropOnPause() || CubeOnPause() || WieldOnPause()) && Took("prop")) return;
        if (HoleOnPause() && Took("climb")) return;
        if (GD.Randf() < Odds("climb", ClimbChance) && TryStartClimb() && Took("climb")) return;
        if (GD.Randf() < Odds("hide", HideChance) && HideReady() && TryStartClimb(1f, () => BeginHide(), HideFits) && Took("hide")) return;
        if (GD.Randf() < Odds("hide", SideHideChance) && HideReady() && TryStartSideHide() && Took("hide")) return;
        if (Screens().Count > 1)
        {
            ScreenHopPressure = Math.Min(1.0, ScreenHopPressure + GD.RandRange(ScreenHopStep.Min, ScreenHopStep.Max));
            if (GD.Randf() < Odds("hop", ScreenHopPressure) && TryCrossScreens()) { ScreenHopPressure = 0; Took("hop"); return; }
        }
        var usable = UsableRect();
        var from = _win.Position.X;
        var target = Math.Clamp(from + GD.RandRange(-450, 450), usable.Position.X, usable.End.X - _win.Size.X);
        if (KeepClearSpan() is { } span)
        {
            var half = _win.Size.X / 2;
            for (var tries = 0; tries < 8 && target + half > span.From && target + half < span.To; tries++)
                target = Math.Clamp(from + GD.RandRange(-450, 450), usable.Position.X, usable.End.X - _win.Size.X);
            if (target + half > span.From && target + half < span.To) target = OutsideSpan(target + half, span) - half;       // she goes round it
            target = Math.Clamp(target, usable.Position.X, usable.End.X - _win.Size.X);
        }
        if (Math.Abs(target - from) < 40 || StaysPut()) { ScheduleWander(); return; }
        Took("stroll");
        Stroll(target);
    }

    void Stroll(int target)
    {
        var usable = UsableRect();
        var from = _win.Position.X;
        WalkWithTurn(target > from, from, target, usable.Position.X, usable.End.X - _win.Size.X, x =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
        });
    }

    /// <summary>For the self-test: an ordinary stroll to this place (her middle).</summary>
    public void StrollForTest(int centreX) => Stroll(centreX - _win.Size.X / 2);

    /// <summary>
    /// Walks from x <paramref name="from"/> to <paramref name="to"/>, turning as she goes: the movement starts with the turn
    /// (she speeds up while she rotates into the side view), cruises at the walk's own speed, and slows down while the turn
    /// plays backwards, standing still just as she is facing the front again. Without turn art it is a plain walk.
    /// </summary>
    void WalkWithTurn(bool right, double from, double to, double minX, double maxX, Action<int> apply, Action? arrived = null, bool endInSide = false, float speed = 1f)
    {
        CancelSit();
        // One walk at a time. A walk that is still running, or the wander timer firing in the middle of this one, would start a second
        // walk on top of it: both set her position on every frame (she flickers between two places), and the one that ends first puts
        // her in the standing pose while the other still moves her.
        _tween?.Kill();
        _wander.Stop();
        _strolling = false;
        speed *= Math.Clamp(Pace?.Invoke() ?? 1f, 0.5f, 2f);
        var look = right != _moonwalk;                         // (backwards: the other way than she goes)
        _moonwalk = false;
        (_sillyWalk, _sillyNext) = (_sillyNext, false);
        _sprite.Face(look);
        _sprite.SetPlaybackScale(Cadence(speed));
        var dist = Math.Abs(to - from);
        var dir = right ? 1.0 : -1.0;
        var v = (double)_sprite.SpeedOf(WalkAnimationFor(look), WalkSpeed) * speed;
        var anim = look ? "turn_r" : "turn_l";
        var turn = _sprite.HasAnimation(anim) ? _sprite.AnimationSeconds(anim) / Math.Max(TurnSpeed, 0.01f) : 0.0;
        turn = Math.Min(turn, dist / v);                       // a very short walk: a shorter turn
        // Time the steady part to a whole number of walk cycles, so the walk ends on the frame it began on (the one that
        // matches the turn's last pose) and the turn back to the front starts from it. The distance changes a little.
        var cycle = _sprite.AnimationSeconds(WalkAnimationFor(look)) / Cadence(speed);
        if (turn > 0 && cycle > 0)
        {
            // (ending in the side view, there is no turn back to the front at the end: the walk just stops in mid-stride)
            var tail = endInSide ? 0 : turn;
            var steps = Math.Max(1, Math.Round((dist / v - turn / 2 - tail / 2) / cycle));
            double Far(double n) => v * (turn / 2 + tail / 2 + n * cycle);
            // bound for a place outside the middle of the front window, the rounding must not put her inside it
            var half = _win.Size.X / 2;
            var clear = State == BodyState.Ground && KeepClearSpan() is { } s && (to + half <= s.From || to + half >= s.To) ? KeepClearSpan() : null;
            bool Fits(double n)
            {
                var end = from + dir * Far(n);
                return n >= 1 && end >= minX && end <= maxX && !(clear is { } c && Math.Round(end) + half > c.From && Math.Round(end) + half < c.To);
            }
            // the nearest number of steps that will do, rather a shorter way than a longer one; none = the way as it was asked for
            for (var off = 0; off <= steps; off++)
            {
                if (Fits(steps - off)) { dist = Far(steps - off); break; }
                if (off == 1 && clear != null && Fits(steps + 1)) { dist = Far(steps + 1); break; }
            }
        }
        var total = endInSide ? dist / v + turn / 2 : turn + dist / v;

        // distance covered after t seconds: speeding up over `turn`, steady, slowing down over the last `turn`
        double Covered(double t)
        {
            if (turn <= 0) return v * t;
            if (t < turn) return v * t * t / (2 * turn);
            if (endInSide || t < total - turn) return v * turn / 2 + v * (t - turn);
            var u = total - t;
            return dist - v * u * u / (2 * turn);
        }

        if (turn > 0) Turn(look, false, () => { _walking = true; _sprite.PlayFrom(WalkAnimation(), _sprite.TurnFrame(WalkAnimation())); });
        else { _walking = true; UpdateAnimation(); }

        var slowing = false;
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t =>
        {
            apply((int)Math.Round(from + dir * Covered(t)));
            if (endInSide || slowing || turn <= 0 || t < total - turn) return;
            slowing = true;                                     // the last stretch: turn back to the front while stopping
            _walking = false;
            Turn(look, true, UpdateAnimation);
        }), 0f, (float)total, total);
        _tween.Finished += () =>
        {
            if (endInSide) { arrived?.Invoke(); return; }       // she is still in her side pose, about to jump
            _sprite.SetPlaybackScale(1f);
            _walking = _sillyWalk = false;
            if (!_turning) UpdateAnimation();
            ScheduleWander();
            arrived?.Invoke();
        };
    }


    // ---- Tumbling (ragdoll-lite) ---------------------------------------------------------------
    // She moves as one rigid body (the outline of her "fall" pose) under gravity and turns about her centre, bounces off the ground,
    // the screen's edges and the top edge of windows, loses speed to friction, and when she has come to rest she turns upright and
    // stands up. Only the sprite turns (the window cannot): see BodySprite.SetTumble. The same body is also used for the crystal:
    // sucked in (pulled toward it, shrinking and whitening near it) and popped out (launched, growing and fading from white).

    /// <summary>Let go of her while the pointer moves at least this fast (px/s) and she is thrown.</summary>
    public float TumbleMinSpeed { get; set; } = 800f;
    public float TumbleMaxSpeed { get; set; } = 3200f;                    // px/s: the hardest she can be thrown
    public float TumbleMaxSpin { get; set; } = 14f;                       // rad/s
    public float TumbleGravity { get; set; } = 3000f;
    public float TumbleRestitution { get; set; } = 0.35f;
    public float TumbleFriction { get; set; } = 0.6f;
    /// <summary>Within this distance of the crystal (px) she starts to shrink and whiten.</summary>
    public float SuckShrinkDistance { get; set; } = 260f;
    public float SuckPull { get; set; } = 5200f;
    /// <summary>Seconds a pop-out takes to grow from a white speck to her full size.</summary>
    public double PopSeconds { get; set; } = 0.5;

    enum TumbleMode { Free, Suck, Pop, Spit }

    bool _tumbleActive;
    TumbleMode _tumbleMode;
    Vector2 _tPos, _tVel, _tTarget;       // body centre (desktop px), its velocity, and the crystal's centre while sucked in
    float _tAngle, _tOmega, _tPrevLow;
    double _tTime, _tRest;
    float _tScale = 1f, _tGlow, _suckProgress, _suckInside;
    Action? _tumbleDone;

    /// <summary>True while she is thrown about (also while she is sucked in or popped out).</summary>
    public bool Tumbling => _tumbleActive;
    /// <summary>Her current turn (radians), for the self-test.</summary>
    public float TumbleAngle => _tAngle;
    /// <summary>Raised when a tumble comes to rest and she stands up again (on the ground or on a window).</summary>
    public event Action? TumbleEnded;
    /// <summary>A tumble began: "thrown", "suck" (into the crystal), "pop" (out of it) or "spit" (out of the cow plant). She cries out (the Brain).</summary>
    public event Action<string>? TumbleBegan;

    Vector2 BodyCentre() => (Vector2)_win.Position + new Vector2(_win.Size.X / 2f, _win.Size.Y / 2f);

    bool BeginTumble(TumbleMode mode, Vector2 centre, Vector2 vel, float omega, float angle, float scale, float glow)
    {
        if (_sprite.HasAnimation("fall") == false || BodySprite.TumbleHull.Length < 3) return false;
        StopTween();
        _wander.Stop();
        Perch = WindowId.None;
        _tumbleMode = mode;
        _sledAsked = false;
        _tPos = centre; _tVel = vel; _tOmega = omega; _tAngle = angle;
        _tScale = scale; _tGlow = glow;
        _tTime = 0; _tRest = 0; _suckProgress = 0; _suckInside = 0;
        _tPrevLow = LowestPoint(out _).Y;
        _swingStarted = false;
        _sprite.SetSwing(0);
        SetState(BodyState.Falling);                     // plays "fall": her limbs flail while she is thrown about
        _tumbleActive = true;
        _sprite.SetTumble(_tAngle, _tScale, _tGlow);
        SetProcess(true);
        TumbleBegan?.Invoke(mode switch { TumbleMode.Suck => "suck", TumbleMode.Pop => "pop", TumbleMode.Spit => "spit", _ => "thrown" });
        return true;
    }

    /// <summary>She is thrown with a velocity (px/s) and a spin (rad/s) from where she is.</summary>
    public bool StartTumble(Vector2 velocity, float spin, float angle = 0f) => BeginTumble(TumbleMode.Free, BodyCentre(), velocity, spin, angle, 1f, 0f);

    /// <summary>The body's outline in desktop pixels, and the lowest point of it.</summary>
    Vector2 LowestPoint(out int index)
    {
        var hull = BodySprite.TumbleHull;
        var best = new Vector2(0, float.MinValue);
        index = 0;
        var c = Mathf.Cos(_tAngle); var s = Mathf.Sin(_tAngle);
        for (var i = 0; i < hull.Length; i++)
        {
            var h = hull[i] * _tScale;
            var p = _tPos + new Vector2(h.X * c - h.Y * s, h.X * s + h.Y * c);
            if (p.Y > best.Y) { best = p; index = i; }
        }
        return best;
    }

    void PlaceTumble()
    {
        // Her window never hangs over the edge of the monitors (the part outside is not composed, and shows an unpainted strip when it
        // comes back into view: the white she flashed when she was thrown against the floor): it is slid back, and she is drawn off its middle.
        var want = new Vector2I(Mathf.RoundToInt(_tPos.X - _win.Size.X / 2f), Mathf.RoundToInt(_tPos.Y - _win.Size.Y / 2f));
        var actual = Lily.Platform.OverlayWindow.Keep(new Rect2I(want, _win.Size));
        _win.Position = actual;
        _sprite.SetTumble(_tAngle, _tScale, _tGlow, want - actual);
    }

    void TumbleStep(double delta)
    {
        var dt = (float)Math.Clamp(delta, 0.001, 0.04);
        if (State != BodyState.Falling || Asleep) { _tumbleActive = false; _sprite.EndTumble(); return; }
        _tTime += dt;
        if (_tumbleMode == TumbleMode.Suck) { SuckStep(dt); return; }
        if (_tumbleMode == TumbleMode.Pop)
        {
            var k = Mathf.Clamp((float)(_tTime / PopSeconds), 0f, 1f);
            _tScale = Mathf.Lerp(0.12f, 1f, 1f - (1f - k) * (1f - k));
            _tGlow = 1f - k;
            if (k >= 1f && _tumbleDone != null) { var d = _tumbleDone; _tumbleDone = null; d(); }
        }
        if (_tumbleMode == TumbleMode.Spit) _tScale = Math.Min(1f, _tScale + dt * 2.5f);
        _tVel.Y += TumbleGravity * K * dt;
        _tPos += _tVel * dt;
        _tAngle += _tOmega * dt;
        _tOmega *= Mathf.Exp(-0.15f * dt);

        // the outer edge of all the monitors: walls and ceiling
        var screens = Screens();
        if (screens.Count > 0)
        {
            var minX = int.MaxValue; var maxX = int.MinValue; var minY = int.MaxValue;
            foreach (var sc in screens) { minX = Math.Min(minX, sc.Position.X); maxX = Math.Max(maxX, sc.End.X); minY = Math.Min(minY, sc.Position.Y); }
            var reach = BodySprite.TumbleRadius * _tScale * 0.6f;                    // the body, not the whole circle, bounces off the walls
            if (_tPos.X < minX + reach) { _tPos.X = minX + reach; _tVel.X = Math.Abs(_tVel.X) * 0.5f; _tOmega *= 0.8f; }
            if (_tPos.X > maxX - reach) { _tPos.X = maxX - reach; _tVel.X = -Math.Abs(_tVel.X) * 0.5f; _tOmega *= 0.8f; }
            if (_tPos.Y < minY + reach) { _tPos.Y = minY + reach; _tVel.Y = Math.Abs(_tVel.Y) * 0.4f; }
        }

        // the floor: the lowest point of her outline against the ground, or the top edge of a window she is passing down through
        var low = LowestPoint(out var lowIndex);
        var surface = ScreenAtX((int)low.X).End.Y;
        var onto = WindowId.None;
        if (_tVel.Y > 0)
        {
            // (a little tolerance upward: after a landing the next lowest point of her turning outline can already be a few pixels below the edge)
            // Only a top edge that is really visible there counts: a window hidden behind another one is not in her way.
            var feetLimit = (int)Math.Min(_tPrevLow, low.Y) - 30;
            var bestTop = int.MaxValue;
            foreach (var id in _sensor.StandableWindows(PerchMinTopY))
            {
                if (!_sensor.TryGetBounds(id, out var r) || r.Y < feetLimit || r.Y >= bestTop || r.Y >= surface || low.Y < r.Y || low.X < r.X || low.X > r.Right) continue;
                if (!_sensor.IsTopEdgeVisible(id, (int)low.X)) continue;
                bestTop = r.Y; onto = id;
            }
            if (!onto.IsNone) surface = bestTop;
        }
        _tPrevLow = low.Y;
        var inContact = false;
        if (low.Y >= surface)
        {
            inContact = true;
            if (TrySled(surface, onto)) return;
            ResolveContact(low - _tPos, low.Y - surface);
        }
        PlaceTumble();

        if (inContact)
        {
            _tOmega = Mathf.Clamp(_tOmega * Mathf.Exp(-2.5f * dt), -TumbleMaxSpin, TumbleMaxSpin);   // rolling friction
            var resting = _tVel.Length() < 70f && Math.Abs(_tOmega) < 1.6f;
            _tRest = resting ? _tRest + dt : 0;
            if (_tRest >= 0.25 || _tTime > 7.0) Settle(surface, onto);
        }
        else _tRest = 0;
    }

    /// <summary>A rigid body hits a flat floor at <paramref name="r"/> (from her centre): bounce, spin and friction from the impulse at that point.</summary>
    void ResolveContact(Vector2 r, float penetration)
    {
        _tPos.Y -= penetration;
        var inertia = Mathf.Pow(BodySprite.TumbleRadius * _tScale * 0.8f, 2f);
        var vContact = _tVel + _tOmega * new Vector2(-r.Y, r.X);
        if (vContact.Y <= 0) return;                                                // already moving away
        var e = vContact.Y > 220f ? TumbleRestitution : 0f;                        // small speeds do not bounce: she settles instead of jittering
        var j = (1f + e) * vContact.Y / (1f + r.X * r.X / inertia);
        _tVel.Y -= j;
        _tOmega -= j * r.X / inertia;
        var jt = Mathf.Clamp(-vContact.X / (1f + r.Y * r.Y / inertia), -TumbleFriction * j, TumbleFriction * j);
        _tVel.X += jt;
        _tOmega -= jt * r.Y / inertia;
    }

    /// <summary>She has come to rest: she turns upright (the nearest way round), stands on the surface and carries on as usual.</summary>
    void Settle(float surfaceY, WindowId onto)
    {
        _tumbleActive = false;
        var from = Mathf.Wrap(_tAngle, -Mathf.Pi, Mathf.Pi);
        var startY = _tPos.Y;
        var endY = surfaceY - BodySprite.FeetY + _win.Size.Y / 2f;                // window y = surface - FeetY, so the centre is that far down
        var startX = _tPos.X;
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t =>
        {
            var e = t * t * (3f - 2f * t);
            _tAngle = Mathf.Lerp(from, 0f, e);
            _tPos = new Vector2(startX, Mathf.Lerp(startY, endY, e));
            PlaceTumble();
        }), 0f, 1f, 0.35);
        _tween.Finished += () =>
        {
            _tAngle = 0; _tPos.Y = endY;
            PlaceTumble();
            _sprite.EndTumble();
            _win.Position = new Vector2I(_win.Position.X, Mathf.RoundToInt(surfaceY - BodySprite.FeetY));
            if (onto.IsNone) { StartOnGround(); LandSquash(0.8f); Landed?.Invoke(); }
            else { SetState(BodyState.Ground); PerchOn(onto, false); LandSquash(0.8f); }
            TumbleEnded?.Invoke();
        };
    }

    // ---- The crystal: sucked in, popped out ----

    /// <summary>
    /// Sucked into the crystal at <paramref name="crystal"/> (desktop px): she is pulled toward it, spinning; once within
    /// <see cref="SuckShrinkDistance"/> she shrinks and whitens, and <paramref name="arrived"/> is called when she has vanished into it.
    /// </summary>
    public bool SuckInto(Vector2 crystal, Action arrived)
    {
        if (Asleep) return false;
        var vel = new Vector2(0, -500f);                                            // a little jump away from the ground first
        if (!BeginTumble(TumbleMode.Suck, BodyCentre(), vel, (float)(GD.Randf() < 0.5f ? -6 : 6), 0f, 1f, 0f)) return false;
        _tTarget = crystal;
        _tumbleDone = arrived;
        BeginScene(new Scene("suck", 12, _ => { }));
        return true;
    }

    void SuckStep(float dt)
    {
        var to = _tTarget - _tPos;
        var dist = to.Length();
        var dir = dist > 0.001f ? to / dist : Vector2.Zero;
        _tVel += dir * SuckPull * K * dt;
        var along = dir * _tVel.Dot(dir);
        _tVel = along + (_tVel - along) * Mathf.Exp(-2.5f * dt);                    // the sideways speed dies away: she homes in
        if (_tVel.Length() > 2200f) _tVel = _tVel.Normalized() * 2200f;
        _tPos += _tVel * dt;
        _tAngle += _tOmega * dt;
        _tOmega = Mathf.MoveToward(_tOmega, Math.Sign(_tOmega == 0 ? 1 : _tOmega) * 14f, 10f * dt);
        // Shrinking and whitening only ever go forward: once she is within reach of the crystal, overshooting it must not fade the
        // glow back out. They also advance with time spent inside the reach, so she goes in even if she keeps slinging past it.
        if (dist < SuckShrinkDistance * K) _suckInside += dt;
        var k = Mathf.Max(_suckProgress, Mathf.Max(Mathf.Clamp(1f - dist / (SuckShrinkDistance * K), 0f, 1f), Mathf.Clamp(_suckInside / 0.7f, 0f, 1f)));
        _suckProgress = k;
        _tScale = 1f - 0.95f * k;
        _tGlow = k;
        PlaceTumble();
        if (dist < 14f || _tScale <= 0.07f || _tTime > 5.0)
        {
            _tumbleActive = false;
            _tScale = 0.05f; _tGlow = 1f;
            PlaceTumble();
            EndScene();
            var d = _tumbleDone; _tumbleDone = null; d?.Invoke();
        }
    }

    /// <summary>
    /// Out of the crystal at <paramref name="crystal"/>: she shoots out of it as a white speck that grows into herself, falls and tumbles to rest.
    /// The caller has made her window visible. <paramref name="grown"/> is called when she has her full size.
    /// </summary>
    public bool PopOutOf(Vector2 crystal, Vector2 velocity, Action? grown)
    {
        Asleep = false;
        if (!BeginTumble(TumbleMode.Pop, crystal, velocity, (float)(GD.Randf() < 0.5f ? -9 : 9), 0f, 0.12f, 1f)) { Asleep = true; return false; }
        _tumbleDone = grown;
        PlaceTumble();
        return true;
    }

    /// <summary>Debug: throws her about now, whatever she was doing (not while held or hidden).</summary>
    public string DebugTumble()
    {
        if (Asleep) return "she is hidden";
        if (State == BodyState.Carried) return "she is being held";
        var dir = GD.Randf() < 0.5f ? -1 : 1;
        return StartTumble(new Vector2(dir * (float)GD.RandRange(900, 1700), -(float)GD.RandRange(900, 1500)), dir * (float)GD.RandRange(6, 12))
            ? "she is thrown and tumbles, then stands up" : "no tumble art";
    }

    // ---- Carrying with the mouse -------------------------------------------------------------

    void OnSpriteInput(InputEvent e)
    {        switch (e)
        {
            case InputEventMouseButton { ButtonIndex: MouseButton.Left } b:
                if (b.Pressed) Grab(); else LetGo();
                break;
            case InputEventMouseButton { ButtonIndex: MouseButton.Right, Pressed: true }:
                OnMenuClick();
                break;
            case InputEventMouseMotion when State == BodyState.Carried:
                PlaceCarried();
                break;
        }
    }

    // ---- Swinging while carried ---------------------------------------------------------------

    /// <summary>Natural frequency (rad/s) and damping ratio of the hanging body; the length is how far (screen px) the body hangs below her hand.</summary>
    public float SwingOmega { get; set; } = 7f;
    public float SwingDamping { get; set; } = 0.22f;
    public float SwingLength { get; set; } = 350f;

    float _swingV, _pointerVx, _pointerVy, _lastPointerX, _lastPointerY;
    bool _swingStarted;

    void ResetSwing()
    {
        _swingV = 0; _pointerVx = 0; _pointerVy = 0; _swingStarted = false;
        _carrySwing = 0; _spin = 0; _spinLevel = 0; _upsideSince = -1; _upsideSaid = false; _shakeTimes.Clear();
        ResetDangle();
        _sprite.SetSwing(0);
    }

    // The hanging body is a real pendulum now: it can swing right round (the whole sprite turns about the window's middle, like the claw
    // line's hanging pose, and the window is moved so her gripping hand stays on the pointer), not only a few degrees inside the frame.
    float _carrySwing;            // radians, positive = her feet out to the right of her hand; unbounded
    float _spin;                  // leaky sum of the signed turning: circles build it up, swinging to and fro does not
    int _spinLevel;               // 0 none, 1 dizzy, 2 very dizzy
    double _upsideSince = -1;
    bool _upsideSaid;
    readonly List<double> _shakeTimes = new();
    double _lastShakeSay = -1e9;
    float _lastShakeSign;

    /// <summary>The hanging body's angle from straight down, radians (0 = hanging straight; wraps to -pi..pi).</summary>
    public float CarrySwing => Mathf.Wrap(_carrySwing, -Mathf.Pi, Mathf.Pi);
    /// <summary>How dizzy the swinging has made her (turns' worth of radians, absolute); falls away when she hangs calmly.</summary>
    public float Dizziness => Mathf.Abs(_spin);
    /// <summary>Radians of net turning (leaky) at which she gets dizzy, and very dizzy; and how fast it drains (per second).</summary>
    public float DizzyAt { get; set; } = 12f;
    public float VeryDizzyAt { get; set; } = 30f;
    public float DizzyDrain { get; set; } = 0.3f;
    public double UpsideDownSeconds { get; set; } = 1.0;

    /// <summary>Something physical is being done to her while she is held: "spun", "spun_hard", "upside_down", "shaken". The Brain gives her a face and a line.</summary>
    public event Action<string>? Handled;

    /// <summary>Test/debug: gives the hanging body an angular speed (rad/s), as a hard swing of the pointer would.</summary>
    public void DebugSpin(float speed) => _swingV = speed;

    /// <summary>Puts the turned body in the window and the window where her gripping hand lands on the pointer.</summary>
    void PlaceCarried()
    {
        // the whole of her swings about the grip; under her arms the body dangles, and a limp arm swings (BodyController.Dangle.cs)
        _sprite.SetHang(-_carrySwing, _dangle, _limp, Vector2.Zero, true);
        var centre = new Vector2(_win.Size.X / 2f, _win.Size.Y / 2f);
        var hand = (centre + ((Vector2)_grab - centre).Rotated(_sprite.HangBodyAngle)).Lerp(_sprite.HangGrip, _grabT);
        var at = new Vector2I(Mathf.RoundToInt(Pointer().X - hand.X), Mathf.RoundToInt(Pointer().Y - hand.Y));
        _win.Position = SlideOntoMonitors(at, shift => _sprite.SetHang(-_carrySwing, _dangle, _limp, shift));
    }

    /// <summary>
    /// Where the window really goes when it would hang over the edge of the monitors: slid back onto them (a window half outside is not
    /// composed, and shows unpainted white when it comes back). <paramref name="redraw"/> then draws the picture that far from the middle,
    /// so she stays where she was meant to be.
    /// </summary>
    Vector2I SlideOntoMonitors(Vector2I want, Action<Vector2> redraw)
    {
        var actual = Lily.Platform.OverlayWindow.Keep(new Rect2I(want, _win.Size));
        redraw(want - actual);
        return actual;
    }

    void CarryStep(float dt)
    {
        var x = Pointer().X;
        var y = Pointer().Y;
        if (!_swingStarted) { _lastPointerX = x; _lastPointerY = y; _swingStarted = true; }
        var v = (x - _lastPointerX) / dt;
        _lastPointerX = x;
        var vy = Mathf.Lerp(_pointerVy, (y - _lastPointerY) / dt, 1f - Mathf.Exp(-dt / 0.03f));
        var accelY = (vy - _pointerVy) / dt;
        _pointerVy = vy;
        _lastPointerY = y;
        var vSmooth = Mathf.Lerp(_pointerVx, v, 1f - Mathf.Exp(-dt / 0.03f));   // the pointer moves in steps: smooth them out
        var accel = (vSmooth - _pointerVx) / dt;
        _pointerVx = vSmooth;

        // a pendulum hanging from the pointer: gravity (less while the pointer drops, more while it climbs) and the pointer's sideways push
        var g = Mathf.Max(SwingOmega * SwingOmega - accelY / SwingLength, 0f);
        _swingV += (-g * Mathf.Sin(_carrySwing) - 2f * SwingDamping * SwingOmega * _swingV - accel / SwingLength * Mathf.Cos(_carrySwing)) * dt;
        _swingV = Mathf.Clamp(_swingV, -40f, 40f);
        var step = _swingV * dt;
        _carrySwing += step;
        if (Mathf.Abs(_carrySwing) > 200f) _carrySwing = Mathf.Wrap(_carrySwing, -Mathf.Pi, Mathf.Pi);
        var still = Mathf.Abs(vSmooth) < 80f && Mathf.Abs(vy) < 80f && Mathf.Abs(_swingV) < 0.5f && Mathf.Abs(CarrySwing) < 0.2f;
        DangleStep(dt, accel, -_swingV, still);
        PlaceCarried();

        // dizziness: circles build it, to and fro does not
        _spin += step - _spin * DizzyDrain * dt;
        var dizzy = Mathf.Abs(_spin);
        if (_spinLevel < 2 && dizzy > VeryDizzyAt) { _spinLevel = 2; Handled?.Invoke("spun_hard"); }
        else if (_spinLevel < 1 && dizzy > DizzyAt) { _spinLevel = 1; Handled?.Invoke("spun"); }
        else if (dizzy < DizzyAt * 0.3f) _spinLevel = 0;

        var now = Time.GetTicksMsec() / 1000.0;
        // upside down for a while
        if (Mathf.Abs(CarrySwing) > 2.4f)
        {
            if (_upsideSince < 0) _upsideSince = now;
            else if (!_upsideSaid && now - _upsideSince >= UpsideDownSeconds) { _upsideSaid = true; Handled?.Invoke("upside_down"); }
        }
        else if (Mathf.Abs(CarrySwing) < 1.5f) { _upsideSince = -1; _upsideSaid = false; }

        // shaken: the pointer rushes to and fro (five turns of direction at speed within two seconds)
        if (Mathf.Abs(vSmooth) > 500f)
        {
            var sign = Mathf.Sign(vSmooth);
            if (sign != _lastShakeSign)
            {
                _lastShakeSign = sign;
                _shakeTimes.Add(now);
                _shakeTimes.RemoveAll(t => now - t > 2.0);
                if (_shakeTimes.Count >= 5 && now - _lastShakeSay > 6.0) { _lastShakeSay = now; _shakeTimes.Clear(); Handled?.Invoke("shaken"); }
            }
        }
    }

    /// <summary>
    /// A damped pendulum hanging from the pointer: when the pointer speeds up, the body lags behind it and swings back
    /// afterwards. Runs only while she is carried.
    /// </summary>
    public override void _Process(double delta)
    {
        MoveStep(delta);
        _carryUpdate?.Invoke((float)delta);                 // last: what she carries goes where her hand is now, not where it was
    }

    void MoveStep(double delta)
    {
        if (_glide != Vector2.Zero) GlideStep(delta);
        if (_tumbleActive) { TumbleStep(delta); return; }
        if (_sledding) { SledStep(delta); return; }
        if (_leapActive) { LeapStep(delta); return; }
        if (_hookActive) { HookStep(delta); return; }
        if (_chaseActive) { ChaseStep(delta); return; }
        if (State != BodyState.Carried) { if (_carryUpdate == null && !_chaseActive && !_leapActive && _glide == Vector2.Zero) SetProcess(false); return; }
        CarryStep((float)Math.Clamp(delta, 0.001, 0.05));
    }

    /// <summary>She was picked up / put down by the user.</summary>
    public event Action? Grabbed;
    public event Action? Released;

    public void BeginCarry()
    {
        Grabbed?.Invoke();
        ResetSwing();
        SetProcess(true);
        StopTween();
        _wander.Stop();
        _sensor.RaiseOverlay(OverlayHandle());     // the taskbar may have gone in front of her: held, she is in front of everything
        Perch = WindowId.None;
        _grabStyle = _sprite.HasAnimation("grab2_start") ? GD.RandRange(1, 2) : 1;   // two ways to hang on, picked at random
        SetState(BodyState.Carried);
        var from = Pointer() - _win.Position;
        _grab = from;
        _grabT = 0f;
        if (!_sprite.TryGetAnchor($"grab{_grabStyle}_start", out var hand)) return;
        CurrentGrip = hand;
        PlaceCarried();     // at once: the tween's first step comes a frame later, and that frame showed the new pose unturned and unplaced
        // she leaps up and grabs the cursor: slide the window so the cursor ends up at her gripping hand
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t =>
        {
            _grabT = t;
            PlaceCarried();
        }), 0f, 1f, 0.14);
    }

    public void EndCarry()
    {
        if (State != BodyState.Carried) return;
        Released?.Invoke();
        SetProcess(false);
        // let go while moving fast: she is thrown and tumbles (the pendulum's lean and swing speed carry over into the spin)
        var thrown = new Vector2(_pointerVx + 0.5f * SwingLength * _swingV * Mathf.Cos(_carrySwing), _pointerVy);
        if (thrown.Length() > TumbleMaxSpeed) thrown = thrown.Normalized() * TumbleMaxSpeed;
        if (new Vector2(_pointerVx, _pointerVy).Length() >= TumbleMinSpeed
            && StartTumble(thrown, Mathf.Clamp(-_swingV + _pointerVx / SwingLength, -TumbleMaxSpin, TumbleMaxSpin), _sprite.HangBodyAngle)) return;
        // let go while she hangs well off the vertical (or spinning): she does not snap upright, she drops turning and tumbles to rest
        if ((Mathf.Abs(CarrySwing) > 0.35f || Mathf.Abs(_swingV) > 3f) && StartTumble(new Vector2(_pointerVx, _pointerVy), Mathf.Clamp(-_swingV, -TumbleMaxSpin, TumbleMaxSpin), _sprite.HangBodyAngle)) return;
        SetState(BodyState.Ground);
        var feetX = _win.Position.X + _win.Size.X / 2;
        var feetY = _win.Position.Y + BodySprite.FeetY;
        var below = _sensor.FindPerchBelow(feetX, feetY, PerchMinTopY);
        if (!below.IsNone && PerchOn(below)) return;
        Fall();
    }

    void StopTween()
    {
        _tween?.Kill();
        _tween = null;
        _squashTween?.Kill();
        _squashTween = null;
        _jumping = false;
        _shooting = false;
        var cutLeap = _leapActive ? _leapDone : null;
        _leapActive = false;
        _leapDone = null;
        var cutDrop = _dropDone;
        _dropDone = null;
        _chaseActive = false;
        _tumbleActive = false;
        _tumbleDone = null;
        _sprite.EndTumble();
        _sprite.SetPlaybackScale(1f);
        _sprite.SetSquash(1f, 1f);
        _walking = _sillyWalk = false;
        _turning = false;
        CancelSit();
        CutNap();
        EndHiccup();
        EndHide();
        EndHook();
        EndPouch();
        EndDig();
        EndWield();
        EndHole();
        EndProp();
        EndDive();
        EndCook();
        EndFish();
        EndHunt();
        EndTarget();
        EndPlant();
        EndCover();
        EndSled();
        if (!_holeSwitch) CutScene();       // (stepping out onto a ledge is still the same trip)
        cutLeap?.Invoke(false, false);      // a leap that was cut short: its caller hears that it is over (see CutLeap)
        cutDrop?.Invoke(false);
    }
}


