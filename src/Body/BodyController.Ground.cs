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
        if (Napping) { CutNap(); UpdateAnimation(); }         // the ground went from under her: she is up at once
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
        LookAtTaskbarSoon();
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

    // ---- A clear seat on the taskbar -----------------------------------------------------------
    // Seated on the taskbar her legs hang over whatever is there. So she sits only where the taskbar is empty: between the program
    // buttons and the tray, not on top of them. Where the buttons are comes from outside (rectangles only); she looks when she
    // wants to sit, and while seated after each foreground change (a program that opens may put its button under her).

    /// <summary>
    /// The stretches of desktop x that are taken on the taskbar at this point (left to right, not overlapping). An empty list =
    /// nothing in the way; null = not known yet (it is being found out). Not set at all = she sits anywhere, as before.
    /// </summary>
    public Func<int, int, IReadOnlyList<(int From, int To)>?>? TaskbarBusy { get; set; }

    /// <summary>The width of taskbar (px) she needs free to sit on it: her hips, hanging legs and hands.</summary>
    public int TaskbarSeatWidth { get; set; } = 110;

    /// <summary>What is taken on the taskbar under her. False while that is not known yet.</summary>
    bool TryGetTaskbarBusy(out IReadOnlyList<(int From, int To)> busy)
    {
        busy = Array.Empty<(int, int)>();
        if (TaskbarBusy == null) return true;
        var raw = _usableRaw();
        var h = TaskbarHeight(raw);
        if (h <= 0 || TaskbarBusy(raw.Position.X + raw.Size.X / 2, raw.End.Y + h / 2) is not { } known) return h <= 0;
        busy = known;
        return true;
    }

    /// <summary>
    /// Where she could sit on the taskbar of her screen (her centre's x): <paramref name="centre"/> itself if it is clear there,
    /// else a spot in the nearest clear stretch that is wide enough, a random bit into it. Null if nowhere is clear, or if it is not known yet.
    /// </summary>
    int? TaskbarSeat(int centre)
    {
        if (!TryGetTaskbarBusy(out var busy)) return null;
        var raw = _usableRaw();
        var half = Mathf.RoundToInt(TaskbarSeatWidth * BodySprite.UiFactor) / 2;
        var lo = raw.Position.X + _win.Size.X / 2;            // her window stays on her screen
        var hi = raw.End.X - _win.Size.X / 2;
        int? best = null;
        var bestWalk = 0;
        var edge = raw.Position.X - half;                     // (the screen's own edge is no icon: she may sit right up to it)
        for (var i = 0; i <= busy.Count; i++)
        {
            var (from, to) = i < busy.Count ? busy[i] : (raw.End.X + half, raw.End.X + half);
            var gapFrom = Math.Max(edge + half, lo);
            var gapTo = Math.Min(from - half, hi);
            edge = Math.Max(edge, to);
            if (gapFrom > gapTo) continue;
            if (centre >= gapFrom && centre <= gapTo) return centre;
            var near = centre < gapFrom ? gapFrom : gapTo;
            var into = centre < gapFrom ? 1 : -1;
            var spot = Math.Clamp(near + into * GD.RandRange(30, 150), gapFrom, gapTo);
            if (best != null && Math.Abs(near - centre) >= bestWalk) continue;
            best = spot;
            bestWalk = Math.Abs(near - centre);
        }
        return best;
    }

    /// <summary>
    /// Sits down on the taskbar where it is clear: right here, or after a walk to the nearest clear stretch. False if she cannot sit
    /// now or nowhere is clear; true if she sits or is on her way.
    /// </summary>
    public bool SitOnTaskbar(string? variant = null, int walks = 2)
    {
        if (State != BodyState.Ground || !CanSitHere || _sit != null || _walking || _turning || _hiding) return false;
        var c = CentreX;
        if (TaskbarSeat(c) is not { } seat) return false;
        if (seat == c) return SitDown(variant);
        if (walks <= 0) return false;
        var usable = UsableRect();
        var half = _win.Size.X / 2;
        SeatWalks++;
        WalkWithTurn(seat > c, _win.Position.X, seat - half, usable.Position.X, usable.End.X - _win.Size.X, x =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
        }, () => TakeSeat(variant, walks - 1, 6));
        return true;
    }

    /// <summary>She has walked to a clear stretch: sits (once the turn to the front is over), or shuffles on if the walk ended short of it.</summary>
    void TakeSeat(string? variant, int walks, int waits)
    {
        if (State != BodyState.Ground || Asleep || _sit != null || _walking) return;
        if (_turning)
        {
            if (waits > 0) GetTree().CreateTimer(0.1).Timeout += () => TakeSeat(variant, walks, waits - 1);
            return;
        }
        SitOnTaskbar(variant, walks);
    }

    /// <summary>How often she has walked to a clear stretch of the taskbar to sit there (for the quiet test).</summary>
    public int SeatWalks { get; private set; }

    /// <summary>What is on the taskbar has changed (or is known now): seated on it with something under her, she gets up.</summary>
    public void TaskbarChanged()
    {
        if (_sit == null || State != BodyState.Ground || Asleep) return;
        if (!TryGetTaskbarBusy(out var busy)) return;
        var half = Mathf.RoundToInt(TaskbarSeatWidth * BodySprite.UiFactor) / 2;
        var c = CentreX;
        foreach (var (from, to) in busy)
            if (c + half > from && c - half < to) { StandUp(); return; }
    }

    /// <summary>Seated on the taskbar, a moment after the front window changed: looks at the taskbar again (a new program's button takes a moment to appear).</summary>
    void LookAtTaskbarSoon()
    {
        if (_lookSoon || TaskbarBusy == null) return;
        _lookSoon = true;
        GetTree().CreateTimer(1.0).Timeout += () =>
        {
            _lookSoon = false;
            TaskbarChanged();                                 // (asking is what makes the answer fresh; a change is told through TaskbarChanged again)
        };
    }

    bool _lookSoon;

    /// <summary>Debug: what she knows of the taskbar under her and where she would sit.</summary>
    public string DebugTaskbar()
    {
        if (TaskbarUnderHer <= 0) return "there is no taskbar showing under her";
        if (TaskbarBusy == null) return "nothing tells her what is on the taskbar: she sits anywhere";
        if (!TryGetTaskbarBusy(out var busy)) return "what is on the taskbar is not known yet (it is being looked at: press again)";
        var c = CentreX;
        var seat = TaskbarSeat(c);
        var taken = busy.Count == 0 ? "nothing" : string.Join(", ", System.Linq.Enumerable.Select(busy, s => $"{s.From}-{s.To}"));
        var verdict = seat == null ? "nowhere is clear enough to sit" : seat == c ? "it is clear where she stands" : $"she would sit near x {seat}";
        return $"taskbar: taken at x {taken}; she is at x {c}, needs {TaskbarSeatWidth} px: {verdict}";
    }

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
