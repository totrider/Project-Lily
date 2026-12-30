using System;
using Godot;

namespace Lily.Body;

/// <summary>
/// Odd walks (pranks of a joke day): a few strolls close together. Backwards = she looks the other way than she goes; her legs step
/// forward all the same, so it is a moonwalk. Silly = her silly walk (animation "silly_side"). Only strolls: whatever else she does
/// meanwhile, she does the usual way.
/// </summary>
public partial class BodyController
{
    /// <summary>Asked on a pause on the ground: true = it has called <see cref="WalkOddly"/>.</summary>
    public Func<bool>? OddWalkOnWander { get; set; }
    /// <summary>Seconds she stands between two of those strolls, and after how long she is done with it whatever came in between.</summary>
    public (double Min, double Max) OddPause { get; set; } = (1.0, 2.5);
    public double OddLongest { get; set; } = 150;

    int _backStrolls, _backTotal;
    double _backUntil;
    bool _moonwalk, _sillyNext;                       // the walk about to start is one
    bool _sillyWalk;                                  // the walk she is in is one
    bool _oddSilly;                                   // which of the two these strolls are
    Action<string>? _backMoment;

    public bool WalksOddly => _backStrolls > 0 && Time.GetTicksMsec() / 1000.0 < _backUntil;
    public bool WalksBackwards => WalksOddly && !_oddSilly;
    public bool WalksSilly => WalksOddly && _oddSilly;

    /// <summary>Her next <paramref name="strolls"/> strolls are backwards, or silly; <paramref name="moment"/> gets "start", "middle" and "end".</summary>
    public void WalkOddly(int strolls, bool silly, Action<string> moment)
    {
        _oddSilly = silly;
        (_backStrolls, _backTotal, _backMoment) = (strolls, strolls, moment);
        _backUntil = Time.GetTicksMsec() / 1000.0 + OddLongest;
    }

    bool StrollOddly()
    {
        if (!WalksOddly && OddWalkOnWander?.Invoke() != true) return false;
        var usable = UsableRect();
        var from = _win.Position.X;
        int lo = usable.Position.X, hi = usable.End.X - _win.Size.X, half = _win.Size.X / 2;
        var target = from;
        for (var tries = 0; tries < 20; tries++)
        {
            var to = Math.Clamp(from + (GD.Randf() < 0.5f ? -1 : 1) * GD.RandRange(140, 340), lo, hi);
            if (Math.Abs(to - from) < 100 || KeepClearSpan() is { } span && to + half > span.From && to + half < span.To) continue;
            target = to;
            break;
        }
        var left = --_backStrolls;
        var tell = _backMoment;
        if (left == _backTotal - 1) tell?.Invoke("start");
        else if (left == _backTotal / 2 - 1 && left > 0) tell?.Invoke("middle");
        void Over() { if (left == 0) tell?.Invoke("end"); }
        if (target == from) { Over(); ScheduleWander(); return true; }             // no room to
        (_moonwalk, _sillyNext) = (!_oddSilly, _oddSilly);
        WalkWithTurn(target > from, from, target, lo, hi, x =>
        {
            if (State == BodyState.Ground) _win.Position = new Vector2I(x, _win.Position.Y);
        }, Over);
        return true;
    }
}
