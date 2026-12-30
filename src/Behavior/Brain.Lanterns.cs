using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>
/// The flying lanterns of Chinese New Year (lunar.json 'lanterns'): now and then during the festival one goes up over her screen, let go
/// by her or drifting by, and on the evening of the Lantern Festival a whole flock, which she starts with her own. Under a
/// signed contract, while the user is there, and never over something full screen.
/// </summary>
public partial class Brain
{
    LanternWindow? _lanterns;
    Timer? _lanternTimer;
    double _lanternPresent = 120, _lanternHand;
    int _nightFrom = 18, _flockTries;
    (double Min, double Max) _lanternFirst = (5, 12), _lanternEvery = (20, 45), _flockEvery = (50, 80);
    int[] _flock = { 0, 0, 0 };
    string[] _lanternReady = Array.Empty<string>(), _lanternGo = Array.Empty<string>(), _flockReady = Array.Empty<string>(), _flockGo = Array.Empty<string>();
    DateTime _nextFlock;

    /// <summary>How many lanterns went up one at a time this run (and how many of them from her hand), how many flocks, and what she last said over one.</summary>
    public int LanternsFlown { get; private set; }
    public int LanternsLetGo { get; private set; }
    public int Flocks { get; private set; }
    public string LastLanternLine { get; private set; } = "";
    /// <summary>Minutes until the next one, as last set.</summary>
    public double LanternWaitMinutes { get; private set; }

    void ReadLanterns(Godot.Collections.Dictionary d)
    {
        string[] Lines(string key) => d[key].AsGodotArray().Select(x => x.AsString()).ToArray();
        (double, double) Span(string key) => (d[key].AsGodotArray()[0].AsDouble(), d[key].AsGodotArray()[1].AsDouble());
        _lanternPresent = d["present_seconds"].AsDouble();
        _lanternHand = d["hand_chance"].AsDouble();
        _nightFrom = d["night_from"].AsInt32();
        (_lanternFirst, _lanternEvery, _flockEvery) = (Span("first_minutes"), Span("every_minutes"), Span("flock_minutes"));
        _flock = d["flock"].AsGodotArray().Select(x => x.AsInt32()).ToArray();
        (_lanternReady, _lanternGo, _flockReady, _flockGo) = (Lines("ready"), Lines("go"), Lines("flock_ready"), Lines("flock_go"));
    }

    /// <summary>From now on lanterns go up by themselves; <paramref name="window"/> is where they fly.</summary>
    public void StartLanterns(LanternWindow window)
    {
        _lanterns = window;
        _lanternTimer = new Timer { OneShot = true };
        _lanternTimer.Timeout += LanternTime;
        AddChild(_lanternTimer);
        _sensor.ForegroundChanged += LanternForeground;
        TreeExiting += () => _sensor.ForegroundChanged -= LanternForeground;
        ScheduleLantern(_lanternFirst);
    }

    void LanternForeground(Platform.WindowId id)
    {
        if (_lanterns is { Active: true } && _sensor.IsFullscreen(id)) _lanterns.PutAway();
    }

    /// <summary>The evening of the Lantern Festival.</summary>
    public bool LanternNight => LunarFestival && LunarYear.Day(Now()) == 14 && Now().Hour >= _nightFrom;
    public bool FlockDue => LanternNight && Now() >= _nextFlock;

    void ScheduleLantern((double Min, double Max) span)
    {
        var wait = (double)_rng.RandfRange((float)span.Min, (float)span.Max);
        var now = Now();
        // the evening's flock does not wait for the turn after it
        if (LunarFestival && LunarYear.Day(now) == 14 && now.Hour < _nightFrom) wait = Math.Min(wait, (now.Date.AddHours(_nightFrom) - now).TotalMinutes + 1);
        if (LanternNight && _nextFlock > now) wait = Math.Min(wait, (_nextFlock - now).TotalMinutes + 0.1);
        LanternWaitMinutes = wait;
        _lanternTimer?.Start(Math.Max(1, wait * 60));
    }

    /// <summary>The lanterns' timer. Not a good moment: it looks again in a minute.</summary>
    public void LanternTime()
    {
        if (!LunarFestival) { _flockTries = 0; ScheduleLantern(_lanternFirst); return; }
        if (Active == null || EnvelopeDue || (IdleFor?.Invoke() ?? 0) >= _lanternPresent || !LanternsCanFly) { _lanternTimer?.Start(60); return; }
        var free = !_busy && !_bubble.Showing;
        if (FlockDue)
        {
            // she wants to start it herself; if she cannot for a while, it goes up without her
            if (free && LanternWith(_body.ShowProp, true)) _flockTries = 0;
            else if (++_flockTries < 5) { _lanternTimer?.Start(60); return; }
            else LooseFlock();
        }
        else if (!(free && _rng.Randf() < _lanternHand && LanternWith(_body.ShowProp, false))) LooseLantern();
        ScheduleLantern(_lanternEvery);
    }

    bool LanternsCanFly => _lanterns is { Active: false } && !_body.Asleep && !_sensor.IsFullscreen(_sensor.GetForeground());

    void LanternSay(string[] lines, string face)
    {
        if (lines.Length == 0 || _body.Asleep) return;
        LastLanternLine = lines[_rng.RandiRange(0, lines.Length - 1)];
        SayWithFace(LastLanternLine, face);
    }

    /// <summary>She takes her own lantern out, says something and lets it fly; with <paramref name="flock"/> the others follow it.</summary>
    bool LanternWith(Func<BodyController.PropPlan, bool> start, bool flock)
    {
        if (!LanternsCanFly) return false;
        var gone = false;
        var ready = flock ? _flockReady : _lanternReady;
        return start(new BodyController.PropPlan(LanternWindow.InHand, ready.Length == 0 ? 2 : ready.Max(l => SpeechBubble.ReadTime(l)),
            Shown: () => LanternSay(ready, "lantern"),
            Ended: done =>
            {
                if (gone) return;                                        // cut short before it flew: she tries again soon
                _lanterns!.PutAway();
                _lanternTimer?.Start(60);
            },
            Release: new BodyController.ReleasePlan(
                at => { var screen = _body.UsableRect(); _lanterns!.Load(flock ? screen : LanternWindow.Column(at, screen)); },
                at =>
                {
                    gone = true;
                    if (!_lanterns!.Active) return;                      // (something full screen came in front)
                    _lanterns.LetGo(at);
                    if (flock) FlockRises();
                    else { LanternsFlown++; LanternsLetGo++; }
                    LanternSay(flock ? _flockGo : _lanternGo, "lantern_go");
                    Changed?.Invoke();
                })));
    }

    void FlockRises()
    {
        _lanterns!.Flock(_flock, _body.UsableRect().End.Y);
        Flocks++;
        _flockTries = 0;
        _nextFlock = Now().AddMinutes(_rng.RandfRange((float)_flockEvery.Min, (float)_flockEvery.Max));
    }

    /// <summary>One drifts up by itself, somewhere on her screen.</summary>
    void LooseLantern()
    {
        var screen = _body.UsableRect();
        var x = screen.Position.X + screen.Size.X * _rng.RandfRange(0.08f, 0.92f);
        _lanterns!.Load(LanternWindow.Column(new Vector2(x, screen.End.Y), screen));
        _lanterns.Drift(x, screen.End.Y);
        LanternsFlown++;
        Changed?.Invoke();
    }

    void LooseFlock()
    {
        _lanterns!.Load(_body.UsableRect());
        FlockRises();
        Changed?.Invoke();
    }

    // ---- debug ----

    /// <summary>Debug: "hand" = she lets one fly, "drift" = one comes by, "flock" = the whole flock (hers first, if she can), whatever the day.</summary>
    public string DebugLantern(string which)
    {
        if (_lanterns == null) return "no lanterns in this mode";
        if (_lanterns.Active) _lanterns.PutAway();
        if (!LanternsCanFly) return "she is hidden, or something full screen is in front";
        if (which == "drift") { LooseLantern(); return "a lantern drifts up from the bottom of her screen"; }
        var said = "she cannot right now";
        var started = LanternWith(plan => { said = _body.DebugShowProp(plan); return _body.Propping; }, which == "flock");
        if (started) return which == "flock" ? "she lets hers go, and the flock follows" : "she lets a lantern fly";
        if (which != "flock") return said;
        LooseFlock();
        return "the flock goes up without her";
    }
}
