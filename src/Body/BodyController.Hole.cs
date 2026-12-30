using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

// The hole gun as a way to get about: to a ledge she cannot reach on foot, or over to another monitor. She takes the gun out, shoots a
// hole into the ground a step or two ahead of her, and then one at the place she wants to get to (a window's top edge, the floor of the
// other monitor); the orbs fly straight and open the holes where they land (the same aiming as the foam guns: BodyController.Wield). Then
// she walks into the first, thin as a sheet as she goes in, and comes out of the second the same way, and both close. The Brain decides
// when (and what she says); this is the moving.
public partial class BodyController
{
    /// <summary>
    /// One trip: the foot of the hole she goes into and the foot of the one she comes out of (desktop px), which way she is going, and where
    /// it ends: a window's top edge (<see cref="Ledge"/>) or the floor of another monitor.
    /// </summary>
    public sealed record HoleTrip(bool Ledge, WindowId Window, Vector2 Entrance, Vector2 Exit, bool Right, string Where = "", bool? Out = null);

    /// <summary>The Brain's go at a wander: true if she set off on a trip (it asks whether she has the gun, and takes it out).</summary>
    public Func<bool>? HoleOnWander { get; set; }
    /// <summary>How far apart (desktop px) the two holes must be at least.</summary>
    public float HoleMinGap { get; set; } = 450f;
    /// <summary>Chance per pause on the ground, and the seconds between trips.</summary>
    public double HoleChance { get; set; } = 0.06;
    public double HoleCooldown { get; set; } = 300;
    /// <summary>Trips finished since she began (a ledge, another monitor), and where the last one went: "ledge", "monitor" or "".</summary>
    public int HoleTrips { get; private set; }
    public string HoleLast { get; private set; } = "";
    /// <summary>True from the first shot until she has stepped out of the far hole.</summary>
    public bool Holing => _holing;
    /// <summary>Tall a hole stands (desktop px): about her own height.</summary>
    public float HoleHeight => BodySprite.FeetY * 0.95f;

    /// <summary>True while each hole is open all the way (for the self-test).</summary>
    public bool HoleAOpen => _holeA is { IsOpen: true };
    public bool HoleBOpen => _holeB is { IsOpen: true };
    /// <summary>True when neither hole is showing any more (for the self-test).</summary>
    public bool HolesGone => _holeA is not { Busy: true } && _holeB is not { Busy: true };

    bool _holing, _holeSwitch;
    double _lastHole = -1e9;
    HoleWindow? _holeA, _holeB;
    HoleTrip? _trip;

    bool HoleOnPause() => HoleOnWander != null && Time.GetTicksMsec() / 1000.0 - _lastHole >= HoleCooldown && GD.Randf() < Odds("climb", HoleChance) && HoleOnWander();

    /// <summary>Makes ready the windows the holes open in (they take a moment): call it before the gun comes out.</summary>
    public void EnsureHoles()
    {
        if (_holeA != null) return;
        foreach (var blue in new[] { false, true })
        {
            var w = new HoleWindow();
            AddChild(w);
            w.Prepare(_win.Position);
            if (blue) _holeB = w; else _holeA = w;
        }
    }

    Rect2 ScreensRect()
    {
        var r = (Rect2)UsableRect();
        foreach (var s in Screens()) r = r.Merge(s);
        return r;
    }

    /// <summary>
    /// Where she could go by hole from here, picked at random: <paramref name="want"/> "ledge" (the top edge of a window), "monitor" (the floor of
    /// another screen) or "" for either. Null if there is nowhere (she is not free on the ground, or there is no such place to be had).
    /// </summary>
    public HoleTrip? ChooseHoleTrip(string want = "")
    {
        if (!IdleOnGround) return null;
        var usable = UsableRect();
        var half = _win.Size.X / 2;
        var shoulderY = WieldShoulder.Y;
        var surface = usable.End.Y;
        var options = new List<HoleTrip>();

        // the first hole is a step or two ahead of her, towards the place (or the other way if that is too near the edge), and the two
        // must be well apart: no point in a hole right beside the one she comes out of (a window's ledge just above her, say)
        HoleTrip? Make(bool ledge, WindowId id, Vector2 exit, string where = "", bool? outRight = null)
        {
            var toward = exit.X >= CentreX ? 1 : -1;
            foreach (var side in new[] { toward, -toward })
            {
                var wanted = Math.Clamp(CentreX + side * 170, usable.Position.X + half + 30, usable.End.X - half - 30);
                if (Math.Abs(wanted - CentreX) < 100 || exit.DistanceTo(new Vector2(wanted, surface)) < HoleMinGap) continue;
                return new HoleTrip(ledge, id, new Vector2(wanted, surface), exit, exit.X >= wanted, where, outRight);
            }
            return null;
        }
        void Offer(HoleTrip? t) { if (t != null) options.Add(t); }

        if (want is "" or "monitor")
            foreach (var s in Screens())
            {
                if (s.Position.X == usable.Position.X || s.Size.X <= _win.Size.X + 160) continue;
                var right = s.Position.X > usable.Position.X;
                var centre = right ? s.Position.X + half + 30 + GD.RandRange(100, 300) : s.End.X - half - 30 - GD.RandRange(100, 300);
                Offer(Make(false, WindowId.None, new Vector2(centre, s.End.Y), "monitor"));
            }
        if (want is "" or "floor")                                                   // somewhere else along her own floor
        {
            var lo = usable.Position.X + half + 30;
            var hi = usable.End.X - half - 30;
            for (var tries = 0; tries < 8; tries++)
            {
                var x = GD.RandRange((int)lo, (int)Math.Max(lo, hi));
                if (Math.Abs(x - CentreX) < 520) continue;
                if (Make(false, WindowId.None, new Vector2(x, surface), "floor") is { } t) { options.Add(t); break; }
            }
        }
        if (want is "" or "wall")                                                    // the side of the screen: out she walks, away from the wall
        {
            foreach (var left in new[] { true, false })
            {
                var x = left ? usable.Position.X + half + 8 : usable.End.X - half - 8;
                if (Math.Abs(x - CentreX) < 520) continue;
                Offer(Make(false, WindowId.None, new Vector2(x, surface), "wall", left));
            }
        }
        if (want is "" or "ledge")
            foreach (var id in _sensor.StandableWindows(PerchMinTopY))
            {
                if (OffLimits(id) || !_sensor.TryGetBounds(id, out var r) || r.Width < 120) continue;
                for (var tries = 0; tries < 6; tries++)
                {
                    var x = r.Width >= _win.Size.X + 20 ? r.X + GD.RandRange(half + 10, r.Width - half - 10) : r.X + r.Width / 2;
                    if (!_sensor.IsTopEdgeVisible(id, x)) continue;
                    var rise = shoulderY - r.Y;                                    // how far above her shoulder the ledge is
                    var across = Math.Abs(x - CentreX);
                    if (rise > 1.4f * across || -rise > 0.8f * across) continue;    // too steep to aim at from here
                    if (Make(true, id, new Vector2(x, r.Y), "ledge") is { } t) { options.Add(t); break; }
                }
            }
        return options.Count == 0 ? null : options[GD.RandRange(0, options.Count - 1)];
    }

    /// <summary>
    /// The plan for a trip: take the gun out, fire at the ground ahead, fire at the place she is going to, put it away; then (when
    /// that is done and she was not cut short) the walk through. <paramref name="arrived"/> is told when she has come out.
    /// </summary>
    public WieldPlan HolePlan(HoleTrip trip, string weapon, Texture2D picture, double holdSeconds, Action? shown, Action? arrived)
    {
        EnsureHoles();
        var shots = 0;
        var lift = new Vector2(0f, -HoleHeight / 2f);
        Vector2 Target() => (shots == 0 ? trip.Entrance : trip.Exit) + lift;
        return new WieldPlan(weapon, picture, new List<string> { "shoot", "shoot" }, holdSeconds,
            Shown: shown,
            Struck: n => shots = n,
            Toward: () => (Vector2I)Target().Round(),
            ShotBlue: () => shots == 0, DartTarget: Target, DartRadius: 34f * BodySprite.UiFactor, ShotBounds: ScreensRect, DartFixed: true,
            DartHit: (at, _) =>
            {
                var enter = at.DistanceTo(trip.Entrance + lift) <= at.DistanceTo(trip.Exit + lift);
                OpenHole(enter ? trip.Entrance : trip.Exit, !enter);
            },
            Ended: done =>
            {
                if (!done) { CloseHoles(); return; }
                BeginHoleWalk(trip, arrived);
            });
    }

    void OpenHole(Vector2 foot, bool blue)
    {
        var w = blue ? _holeB : _holeA;                                    // (blue here: the far one; its colour is orange, the near one blue: primary fire first)
        w?.Show(foot, HoleHeight, !blue);
    }

    void CloseHoles()
    {
        _holeA?.Close();
        _holeB?.Close();
    }

    const string HoleSceneName = "hole";

    /// <summary>Half in one hole and half in the other she cannot be picked up (she does not bounce either: she is squeezed thin already).</summary>
    void LockHole() { if (!InScene) BeginScene(new Scene(HoleSceneName, 20, _ => { })); }

    /// <summary>The gun is away: she walks into the first hole.</summary>
    void BeginHoleWalk(HoleTrip trip, Action? arrived)
    {
        _holing = true;
        _trip = trip;
        _lastHole = Time.GetTicksMsec() / 1000.0;
        _wander.Stop();
        var half = _win.Size.X / 2;
        var usable = UsableRect();
        var into = (int)trip.Entrance.X - half;                              // her window's x with her middle in the hole
        var from = _win.Position.X;
        var right = into >= from;
        var y = _win.Position.Y;
        void Thin(int x)                                                     // she goes in edge-on, the last stretch
        {
            _sprite.SetSquash(Mathf.Clamp(Math.Abs(into - x) / 60f, 0.03f, 1f), 1f);
            if (Math.Abs(into - x) < 60) LockHole();
        }
        void Arrived()
        {
            if (!_holing || _trip != trip) return;
            LockHole();
            _tween?.Kill();
            _tween = CreateTween();
            var at = _win.Position.X;
            _tween.TweenMethod(Callable.From<float>(t =>
            {
                _win.Position = new Vector2I((int)Mathf.Lerp(at, into, t), y);
                _sprite.SetSquash(Mathf.Lerp(0.3f, 0.03f, t), 1f);
            }), 0f, 1f, 0.14);
            _tween.Finished += () => AwaitFarHole(trip, arrived, right, 40);
        }
        if (Math.Abs(into - from) < 6) { _sprite.Face(right); Arrived(); return; }
        WalkWithTurn(right, from, into, usable.Position.X, usable.End.X - _win.Size.X, x =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, y);
            Thin(x);
        }, Arrived, endInSide: true);
    }

    /// <summary>She is in the first hole: once the far one is open (the orb may still be on its way) she is through.</summary>
    void AwaitFarHole(HoleTrip trip, Action? arrived, bool right, int tries)
    {
        if (!_holing || _trip != trip) return;
        if (_holeB is { IsOpen: true } || tries <= 0)
        {
            if (_holeB is not { Busy: true }) OpenHole(trip.Exit, true);        // (it never opened: it does now)
            HoleThrough(trip, arrived, right);
            return;
        }
        var timer = GetTree().CreateTimer(0.1);
        timer.Timeout += () => AwaitFarHole(trip, arrived, right, tries - 1);
    }

    /// <summary>The far end: she appears in the other hole and walks out of it, growing to her own width.</summary>
    void HoleThrough(HoleTrip trip, Action? arrived, bool right)
    {
        right = trip.Out ?? right;
        _holeA?.Close();
        var half = _win.Size.X / 2;
        var at = new Vector2I((int)trip.Exit.X - half, (int)trip.Exit.Y - BodySprite.FeetY);
        const float Out = 70f;
        void Done()
        {
            if (!_holing || _trip != trip) return;
            _holing = false;
            _trip = null;
            if (SceneName == HoleSceneName) EndScene();
            _sprite.SetSquash(1f, 1f);
            HoleTrips++;
            HoleLast = trip.Ledge ? "ledge" : trip.Where;
            _holeB?.Close();
            arrived?.Invoke();
        }
        void Grow(float walked) => _sprite.SetSquash(Mathf.Lerp(0.03f, 1f, Mathf.Clamp(walked / (Out * 0.7f), 0f, 1f)), 1f);
        if (trip.Ledge)
        {
            _win.Position = at;
            var placed = false;
            _holeSwitch = true;                                                // (perching stops what she was doing: not the trip)
            try { placed = PerchOn(trip.Window, false); }
            finally { _holeSwitch = false; }
            if (!placed)                                                      // the window went away meanwhile: she comes out on the floor under it
            {
                _win.Position = new Vector2I(at.X, GroundYAt((int)trip.Exit.X));
                StartOnGround();
                _holing = true;
                _trip = trip;
                Done();
                return;
            }
            _sprite.SetSquash(0.03f, 1f);
            var maxX = Math.Max(0, _perchRect.Width - _win.Size.X);
            var from = _offsetX;
            var to = Math.Clamp(from + (right ? 1 : -1) * (int)Out, 0, maxX);
            if (Math.Abs(to - from) < 8) { Done(); return; }
            WalkWithTurn(right, from, to, 0, maxX, x =>
            {
                _offsetX = x;
                if (State == BodyState.Perched) ApplyPerchPosition();
                Grow(Math.Abs(x - from));
            }, Done);
            return;
        }
        _win.Position = at;
        _sprite.SetSquash(0.03f, 1f);
        var field = ScreenAtX((int)trip.Exit.X);
        var target = Math.Clamp(at.X + (right ? 1 : -1) * (int)Out, field.Position.X, field.End.X - _win.Size.X);
        if (Math.Abs(target - at.X) < 8) { Done(); return; }
        WalkWithTurn(right, at.X, target, field.Position.X, field.End.X - _win.Size.X, x =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, at.Y);
            Grow(Math.Abs(x - at.X));
        }, Done);
    }

    /// <summary>Ends it at once (called for every interruption, through StopTween): the holes close, she is whole again.</summary>
    void EndHole()
    {
        if (_holeSwitch || !_holing) return;
        _holing = false;
        _trip = null;
        CloseHoles();
    }

    /// <summary>Debug: the Brain asks which trip and starts it; this only says whether there is one to be had.</summary>
    public string DebugHoleTripKinds()
    {
        var any = new List<string>();
        for (var i = 0; i < 40 && any.Count < 4; i++)
            if (ChooseHoleTrip() is { } t && !any.Contains(t.Where)) any.Add(t.Where);
        return any.Count == 0 ? "nowhere to go by hole from here" : string.Join(" and ", any);
    }
}
