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
