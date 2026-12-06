using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

/// <summary>
/// Where the ground is. Normally it is the top of the taskbar (the bottom of a screen's usable area). While a full-screen
/// program hides the taskbar on a screen, the ground there is the bottom edge of the monitor itself, and she hops down to it;
/// when the taskbar comes back she hops up again. Re-checked only on window events; nothing here polls.
/// </summary>
public partial class BodyController
{
    /// <summary>Every monitor's whole rectangle (taskbar included). The quiet self-test replaces it with made-up monitors.</summary>
    public Func<IReadOnlyList<Rect2I>> Monitors { get; set; } = () =>
    {
        var list = new List<Rect2I>();
        for (var i = 0; i < DisplayServer.GetScreenCount(); i++) list.Add(new Rect2I(DisplayServer.ScreenGetPosition(i), DisplayServer.ScreenGetSize(i)));
        return list;
    };

    static IReadOnlyList<Rect2I> SystemScreens()
    {
        var list = new List<Rect2I>();
        for (var i = 0; i < DisplayServer.GetScreenCount(); i++) list.Add(DisplayServer.ScreenGetUsableRect(i));
        return list;
    }

    // what was handed in (usable areas as the system reports them); the public properties hand out the areas with the ground applied
    Func<Rect2I> _usableRaw;
    Func<IReadOnlyList<Rect2I>> _screensRaw = SystemScreens;
    readonly Func<Rect2I> _usable;
    readonly Func<IReadOnlyList<Rect2I>> _screens;

    /// <summary>Screens whose taskbar is hidden right now: the usable area as reported, and the y of the monitor's bottom edge.</summary>
    readonly Dictionary<Rect2I, int> _sunk = new();
    bool _groundMoved;

    Rect2I WithGround(Rect2I raw) =>
        _sunk.TryGetValue(raw, out var bottom) ? new Rect2I(raw.Position, new Vector2I(raw.Size.X, bottom - raw.Position.Y)) : raw;

    IReadOnlyList<Rect2I> ScreensWithGround()
    {
        var raw = _screensRaw();
        if (_sunk.Count == 0) return raw;
        var list = new List<Rect2I>(raw.Count);
        foreach (var r in raw) list.Add(WithGround(r));
        return list;
    }

    /// <summary>Height of a taskbar along the bottom of this screen (usable area as reported), or 0.</summary>
    int TaskbarHeight(Rect2I raw)
    {
        foreach (var m in Monitors())
            if (m.Position == raw.Position && m.Size.X == raw.Size.X && m.End.Y > raw.End.Y) return m.End.Y - raw.End.Y;
        return 0;
    }

    /// <summary>Height of the taskbar she is standing on, or 0 (no taskbar along the bottom of her screen, or it is hidden).</summary>
    public int TaskbarUnderHer
    {
        get
        {
            var raw = _usableRaw();
            return _sunk.ContainsKey(raw) ? 0 : TaskbarHeight(raw);
        }
    }

    /// <summary>True while the taskbar of her screen is hidden by a full-screen program and the ground is the monitor's bottom edge.</summary>
    public bool GroundSunk => _sunk.ContainsKey(_usableRaw());

    /// <summary>Looks again at which taskbars are hidden. Returns true if the ground moved on some screen.</summary>
    bool RefreshGround(bool quiet = false)
    {
        var changed = false;
        foreach (var raw in _screensRaw())
        {
            var h = TaskbarHeight(raw);
            var hidden = h > 0 && _sensor.IsCoveredByFullscreen(raw.Position.X + raw.Size.X / 2, raw.End.Y + h / 2);
            if (hidden == _sunk.ContainsKey(raw)) continue;
            changed = true;
            if (hidden) _sunk[raw] = raw.End.Y + h;
            else _sunk.Remove(raw);
        }
        if (changed && !quiet) OnGroundMoved();
        return changed;
    }

    /// <summary>The ground is somewhere else now: she goes there at once if she is free, or the next time she is.</summary>
    void OnGroundMoved()
    {
        if (Asleep) return;                                   // waking up puts her on the ground anyway
        if (IdleOnGround && !_chaseActive && !_leapActive && !_tumbleActive)
        {
            if (_win.Position.Y != GroundY()) HopToGround();
        }
        else _groundMoved = true;
    }

    /// <summary>After the ground moved while she was busy: hops to it now. True if she is hopping.</summary>
    bool SettleOnMovedGround()
    {
        if (!_groundMoved) return false;
        _groundMoved = false;
        if (Asleep || State != BodyState.Ground || _win.Position.Y == GroundY()) return false;
        HopToGround();
        return true;
    }

    /// <summary>A small jump from where she stands down (or up) to the ground of her screen.</summary>
    void HopToGround()
    {
        StopTween();
        _wander.Stop();
        _groundMoved = false;
        var start = _win.Position;
        SetState(BodyState.Hopping);
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(t =>
        {
            var y = Mathf.Lerp(start.Y, GroundY(), t) - Mathf.Sin(t * Mathf.Pi) * HopHeight * 0.7f;   // read live: the ground may move again
            _win.Position = new Vector2I(start.X, (int)y);
            var st = Mathf.Abs(Mathf.Cos(t * Mathf.Pi));
            _sprite.SetSquash(1f - 0.07f * st, 1f + 0.09f * st);
        }), 0f, 1f, HopSeconds);
        _tween.Finished += () =>
        {
            _win.Position = new Vector2I(start.X, GroundY());
            StartOnGround();
            LandSquash(0.7f);
        };
    }

    /// <summary>
    /// Seated on the taskbar her legs hang in front of it, and the taskbar is an always-on-top window like hers: whenever it is
    /// used (a click on it, the Start menu) or the shell re-asserts it, it goes in front of her and cuts her legs off. So while she
    /// sits there she is put in front again on every foreground change, and once more a moment later (the shell reacts to the same
    /// event after us). Events and a one-shot timer only.
    /// </summary>
    void StayInFrontOfTaskbar()
    {
        if (_sit == null || State != BodyState.Ground || Asleep) return;
        _sensor.RaiseOverlay(OverlayHandle());
        TaskbarRaises++;
        if (_raiseAgain) return;
        _raiseAgain = true;
        GetTree().CreateTimer(0.3).Timeout += () =>
        {
            _raiseAgain = false;
            if (_sit == null || State != BodyState.Ground || Asleep) return;
            _sensor.RaiseOverlay(OverlayHandle());
            TaskbarRaises++;
        };
    }

    bool _raiseAgain;

    /// <summary>How often she has put herself in front of the taskbar (for the quiet test).</summary>
    public int TaskbarRaises { get; private set; }

    /// <summary>Debug: pretends the taskbar of her screen is hidden (or shown again), until the next real window event says otherwise.</summary>
    public string DebugSinkGround()
    {
        if (Asleep) return "she is hidden";
        var raw = _usableRaw();
        if (_sunk.Remove(raw)) { OnGroundMoved(); return "the taskbar counts as showing again: she hops back up onto it"; }
        var h = TaskbarHeight(raw);
        if (h <= 0) return "there is no taskbar along the bottom of her screen";
        _sunk[raw] = raw.End.Y + h;
        OnGroundMoved();
        return State == BodyState.Ground ? "the taskbar counts as hidden: she hops down to the bottom of the monitor" : "the taskbar counts as hidden: she lands on the bottom of the monitor next time she comes down";
    }
}
