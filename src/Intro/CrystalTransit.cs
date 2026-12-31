using System;
using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.Intro;

/// <summary>
/// The crystal as a way in and out, outside the first-start intro:
///   <see cref="SuckIn"/> (the tray's Quit): a crystal opens in the middle of her screen, she tumbles toward it, shrinks and whitens as
///   she gets close, and vanishes into it; the crystal closes and <c>done</c> is called (the app quits).
///   <see cref="PopOut"/> (program start, tray's Show Lily): the crystal opens, she shoots out of it as a white speck that grows into
///   her, tumbles to rest and stands up; the crystal closes.
/// Everything is driven by the body's frame callback while the effect runs and by tweens/timers; nothing polls.
/// </summary>
public partial class CrystalTransit : Node
{
    readonly Window _lily;
    readonly long _lilyHandle;
    readonly IDesktopSensor _sensor;
    readonly BodyController _body;
    readonly BodySprite _sprite;
    readonly Func<Rect2I> _usable;
    readonly Func<Color> _tint;

    /// <summary>Speeds the whole effect up (the quiet test; 1 = as designed).</summary>
    public float Speed { get; set; } = 1f;

    /// <summary>An effect is running (a second request is ignored; the tray's Quit asked twice quits at once).</summary>
    public bool Busy { get; private set; }

    public CrystalWindow? Crystal { get; private set; }

    public CrystalTransit(Window lily, long lilyHandle, IDesktopSensor sensor, BodyController body, BodySprite sprite, Func<Rect2I> usable, Func<Color>? tint = null)
    {
        _lily = lily; _lilyHandle = lilyHandle; _sensor = sensor; _body = body; _sprite = sprite; _usable = usable;
        _tint = tint ?? (() => CrystalTint.FromWallpaper(_sensor.GetWallpaperPath()));
    }

    CrystalWindow OpenCrystal()
    {
        var crystal = new CrystalWindow(_tint()) { Raise = h => _sensor.RaiseOverlay(h), Speed = Speed, Interactive = false };
        AddChild(crystal);
        crystal.Place(_usable());
        _sensor.ConfigureOverlayWindow(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, crystal.GetWindowId()));
        Crystal = crystal;
        return crystal;
    }

    void CloseCrystal(CrystalWindow crystal, Action? done)
    {
        crystal.Closed += () =>
        {
            crystal.QueueFree();
            if (Crystal == crystal) Crystal = null;
            Busy = false;
            done?.Invoke();
        };
        crystal.Close();
    }

    SceneTreeTimer After(double seconds) => GetTree().CreateTimer(seconds / Speed);

    // ---- Out of the crystal ----

    public void PopOut(Action? done = null)
    {
        if (Busy) return;
        Busy = true;
        // she is in the crystal: nothing of her is on the screen until it has opened
        _body.Sleep();
        _sprite.Pause();
        _sensor.SetOverlayVisible(_lilyHandle, false);
        var crystal = OpenCrystal();
        crystal.Appeared += () => Release(crystal, done);
        crystal.Appear();
    }

    void Release(CrystalWindow crystal, Action? done)
    {
        crystal.Flash();
        var centre = crystal.CentrePoint;
        _sprite.HoldRegion();                                          // the window is shown with a tiny region first (no white box), see BodySprite
        _lily.Position = new Vector2I((int)centre.X - _lily.Size.X / 2, (int)centre.Y - _lily.Size.Y / 2);
        _sprite.Resume();
        var side = GD.Randf() < 0.5f ? -1 : 1;
        if (!_body.PopOutOf(centre, new Vector2(side * (float)GD.RandRange(150, 420), -(float)GD.RandRange(850, 1150)), null))
        {
            _body.Wake();                                              // no tumble art: she just stands there
        }
        _sensor.SetOverlayVisible(_lilyHandle, true);
        ReleaseRegionLater();
        After(0.8).Timeout += () => CloseCrystal(crystal, done);
    }

    async void ReleaseRegionLater()
    {
        for (var i = 0; i < 3; i++) await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
        _sprite.ReleaseRegion();
    }

    // ---- The empty crystal (a joke day) ----

    /// <summary>Seconds between two rattles while it waits to be clicked.</summary>
    const double RattleEvery = 9;
    PopperWindow? _confetti;

    /// <summary>The empty crystal is there and waits for the user's click; nothing of her is on the screen.</summary>
    public bool Waiting { get; private set; }
    /// <summary>The confetti has gone off (for the self-test).</summary>
    public bool Banged { get; private set; }
    /// <summary>She has been hidden meanwhile: she does not come in.</summary>
    public Func<bool>? StaysAway { get; set; }

    /// <summary>
    /// A prank in the place of <see cref="PopOut"/>: the crystal comes and waits for a click, however long it takes, so that nobody
    /// misses it. Then (<paramref name="clicked"/>) only confetti comes out, the crystal closes, and she walks in from the side of
    /// the screen; <paramref name="here"/> once she stands there.
    /// </summary>
    public void PopNothing(Action? clicked = null, Action? here = null)
    {
        if (Busy) return;
        Busy = Waiting = true;
        Banged = false;
        _body.Sleep();
        _sprite.Pause();
        _sensor.SetOverlayVisible(_lilyHandle, false);
        if (_confetti == null)
        {
            AddChild(_confetti = new PopperWindow());
            _confetti.Open(_usable().Position, _sensor);
        }
        var crystal = OpenCrystal();
        void Rattle()
        {
            if (!Waiting || Crystal != crystal) return;
            crystal.Rattle();
            After(RattleEvery).Timeout += Rattle;
        }
        crystal.Appeared += () => After(RattleEvery / 2).Timeout += Rattle;
        crystal.Tapped = () =>
        {
            Waiting = false;
            clicked?.Invoke();
            crystal.Rattle();
            var screen = _usable();
            var up = crystal.CentrePoint - new Vector2(0, screen.Size.Y * 0.3f);
            _confetti.Load(crystal.CentrePoint, up, screen);
            _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _confetti.GetWindowId()));
            After(0.4).Timeout += () =>
            {
                Banged = true;
                crystal.Flash();
                _confetti.Fire(crystal.CentrePoint);
            };
            After(2.2).Timeout += () => CloseCrystal(crystal, () => WalkIn(here));
        };
        crystal.Appear();
    }

    /// <summary>The empty crystal is put away unclicked (she is hidden through the tray, say).</summary>
    public void CallOff()
    {
        if (!Waiting) return;
        Busy = Waiting = false;
        Crystal?.QueueFree();
        Crystal = null;
    }

    void WalkIn(Action? here)
    {
        if (StaysAway?.Invoke() == true) return;
        var room = _usable();
        var left = GD.Randf() < 0.5f;
        _sprite.HoldRegion();
        // just inside the edge: a window that hangs over the edge of the monitors shows white
        _lily.Position = new Vector2I(left ? room.Position.X : room.End.X - _lily.Size.X, _lily.Position.Y);
        _sprite.Resume();
        _body.Wake();
        _sensor.SetOverlayVisible(_lilyHandle, true);
        ReleaseRegionLater();
        var x = _body.CentreX + (left ? 1 : -1) * (int)(170 * BodySprite.ArtScale);
        if (!_body.Chase(() => x, 10, 30, null, _ => here?.Invoke(), false, 1.3f)) here?.Invoke();
    }

    // ---- Into the crystal ----

    /// <summary>
    /// Sucks her into a crystal, then calls <paramref name="done"/> once the crystal has closed. If she is hidden already (or an effect is
    /// running) <paramref name="done"/> is called at once.
    /// </summary>
    public void SuckIn(Action? done = null)
    {
        if (Busy || _body.Asleep) { done?.Invoke(); return; }
        Busy = true;
        var crystal = OpenCrystal();
        var arrived = false;
        void Arrived()
        {
            if (arrived) return;
            arrived = true;
            crystal.Flash();
            _sensor.SetOverlayVisible(_lilyHandle, false);              // she has gone in
            _body.Sleep();
            _sprite.Pause();
            After(0.45).Timeout += () => CloseCrystal(crystal, done);
        }
        crystal.Appeared += () =>
        {
            if (!_body.SuckInto(crystal.CentrePoint, Arrived)) { Arrived(); return; }
            After(6.0).Timeout += Arrived;                              // picked up on the way (the tumble was cancelled): she goes in anyway
        };
        crystal.Appear();
    }
}
