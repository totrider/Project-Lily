using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// Window traps (assets/data/traps.json): while she stands on a window she now and then rigs a bucket or a party popper on its
/// top edge, then hops off and keeps off that window. Moving, resizing, minimising or closing it springs it. A trap that throws
/// something ("ranged") is also sprung by a click in that window well away from it, and throws at the click; the others by the
/// pointer going over them. Still standing on the window she is caught and thrown off; otherwise she is delighted. Mischief, so it
/// needs the contract at Cheeky or Gremlin. It looks only at the window's rectangle, where the pointer is and where a click lands.
/// </summary>
public partial class Brain
{
    sealed record TrapKind(string Id, bool Ranged, string[] Rig, string[] Delighted, string[] Poked, string[] Caught);

    readonly List<TrapKind> _trapKinds = new();
    string[] _trapPacked = Array.Empty<string>();
    TrapWindow? _trap;
    Timer? _trapTimer, _trapHover;
    bool _trapHoverReady;                       // the pointer has been off it since it was set, so it cannot go off under a resting pointer
    WindowId _trapOn = WindowId.None;
    DesktopRect _trapRect;
    int _trapOffset;                            // from the window's left edge
    double _trapSince, _trapDone = -1e9, _trapCheck = 20;

    /// <summary>The chance per check that she rigs one, the peace after one and how long she waits for it to spring (seconds).</summary>
    public double TrapChance { get; set; } = 0.1;
    public double TrapCooldown { get; set; } = 900;
    public double TrapPatience { get; set; } = 600;
    /// <summary>A click nearer a ranged trap than this (art px) does not spring it: thrown that short it looks like nothing.</summary>
    public float TrapRange { get; set; } = 100;
    /// <summary>Clicks count only after this long (seconds), so she has hopped off first.</summary>
    public double TrapClickDelay { get; set; } = 3;
    /// <summary>True while a trap stands armed, and what kind.</summary>
    public bool TrapArmed => !_trapOn.IsNone;
    public string TrapKindArmed => TrapArmed ? _trap?.Kind ?? "" : "";
    /// <summary>The last one that sprang: whether she was caught in it. Null before any.</summary>
    public bool? LastTrapCaughtHer { get; private set; }
    public string LastTrapLine { get; private set; } = "";

    /// <summary>Gives her somewhere to put traps; without this she sets none.</summary>
    public void StartTraps(TrapWindow window, string path = "res://assets/data/traps.json")
    {
        _trap = window;
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushWarning($"Lily: cannot read {path}"); return; }
        var d = parsed.AsGodotDictionary();
        static string[] Lines(Godot.Collections.Dictionary from, string key) => from.ContainsKey(key) ? from[key].AsGodotArray().Select(v => v.AsString()).ToArray() : Array.Empty<string>();
        double Num(string key, double fallback) => d.ContainsKey(key) ? d[key].AsDouble() : fallback;
        _trapCheck = Num("check_seconds", _trapCheck);
        TrapChance = Num("chance", TrapChance);
        TrapCooldown = Num("cooldown", TrapCooldown);
        TrapPatience = Num("patience", TrapPatience);
        TrapRange = (float)Num("range", TrapRange);
        _trapPacked = Lines(d, "packed");
        _trapKinds.Clear();
        if (d.ContainsKey("kinds"))
            foreach (var v in d["kinds"].AsGodotArray())
            {
                var k = v.AsGodotDictionary();
                _trapKinds.Add(new TrapKind(k["id"].AsString(), k.ContainsKey("ranged") && k["ranged"].AsBool(), Lines(k, "rig"), Lines(k, "delighted"), Lines(k, "poked"), Lines(k, "caught")));
            }
        _trapTimer = new Timer { WaitTime = _trapCheck, Autostart = true };
        _trapTimer.Timeout += OnTrapCheck;
        AddChild(_trapTimer);
        _trapHover = new Timer { WaitTime = 0.08 };
        _trapHover.Timeout += OnTrapHover;
        AddChild(_trapHover);
        _body.OffLimits = id => TrapArmed && id == _trapOn;
        _sensor.WindowMoved += OnTrapWindowMoved;
        _sensor.WindowGone += OnTrapWindowGone;
        _sensor.ForegroundChanged += OnTrapForeground;       // something may now lie over it, or no longer
        _sensor.WindowClicked += OnTrapClick;
        TreeExiting += () =>
        {
            _sensor.WindowMoved -= OnTrapWindowMoved;
            _sensor.WindowGone -= OnTrapWindowGone;
            _sensor.ForegroundChanged -= OnTrapForeground;
            _sensor.WindowClicked -= OnTrapClick;
            _sensor.SetClickWatch(false);
        };
    }

    void OnTrapForeground(WindowId id)
    {
        if (TrapArmed) OnTrapCheck();
    }

    string TrapLine(string[] lines) => lines.Length == 0 ? "" : lines[_rng.RandiRange(0, lines.Length - 1)];

    /// <summary>Why she may not rig one now, or "" if she may.</summary>
    string TrapBlocked()
    {
        if (_trap == null || _trapKinds.Count == 0) return "no traps in this mode";
        if (TrapArmed || _trap.Active) return "one is set already";
        if (!Pesters) return "it needs mischief at Cheeky or Gremlin (or a signed contract)";
        if (StreamerOn) return "streamer mode is on";
        if (_busy || _body.Asleep || !_body.CanAct) return "she is busy";
        if (_body.State != BodyController.BodyState.Perched || _body.Perch.IsNone) return "she has to be standing on a window";
        if (_body.Sitting != null) return "she is sitting down";
        if (_sensor.IsFullscreen(_sensor.GetForeground())) return "a fullscreen window is in front";
        return "";
    }

    void OnTrapCheck()
    {
        if (_trap == null) return;
        if (TrapArmed)
        {
            if (Seconds() - _trapSince > TrapPatience) PackTrap(true);
            // covered by another window it is not drawn over that one; it shows again when the edge is in view
            else if (!_sensor.IsTopEdgeVisible(_trapOn, _trapRect.X + _trapOffset) || _sensor.IsFullscreen(_sensor.GetForeground())) _trap.PutAway();
            else if (!_trap.Active) _trap.Arm(_trapArmedKind, TrapFoot(_trapRect));
            LeaveTrap();                        // if she could not get off it before, or was put back on it
            return;
        }
        if (Seconds() - _trapDone < TrapCooldown || _bubble.Showing || _rng.Randf() >= PartyTrapChance || TrapBlocked().Length > 0) return;
        RigTrap(PickTrap());
    }

    /// <summary>Any of them alike, except on a party day, when the fitting one is favoured.</summary>
    TrapKind PickTrap()
    {
        var roll = _rng.Randf() * _trapKinds.Sum(k => PartyTrapFavour(k.Id));
        foreach (var k in _trapKinds)
        {
            roll -= PartyTrapFavour(k.Id);
            if (roll <= 0) return k;
        }
        return _trapKinds[^1];
    }

    string _trapArmedKind = "";

    Vector2I TrapFoot(DesktopRect r) => new(r.X + _trapOffset, r.Y);

    bool TrapFarEnough(Vector2I at, Vector2I foot) => ((Vector2)(at - foot)).Length() >= TrapRange * BodySprite.ArtScale;

    /// <summary>A click in the window a ranged trap stands on springs it, at the click.</summary>
    void OnTrapClick(WindowId id, int x, int y)
    {
        if (!TrapArmed || !_trapKinds.First(k => k.Id == _trapArmedKind).Ranged || Seconds() - _trapSince < TrapClickDelay) return;
        // on a ledge inside a window, the click is on that window
        if (id != (_sensor is LedgeSensor ledges && ledges.IsLedge(_trapOn) ? ledges.ParentOf(_trapOn) : _trapOn)) return;
        var rect = _sensor.TryGetBounds(_trapOn, out var now) ? now : _trapRect;
        var at = new Vector2I(x, y);
        if (TrapFarEnough(at, TrapFoot(rect))) SpringTrap(rect, at);
    }

    /// <summary>She gets out of her own trap's way: down off the window it stands on.</summary>
    void LeaveTrap()
    {
        if (TrapArmed && !_busy && _body.CanAct && _body.State == BodyController.BodyState.Perched && _body.Perch == _trapOn) _body.Fall();
    }

    /// <summary>The pointer on the drawn trap springs it (the trap itself lets every click through, so its place is watched).</summary>
    void OnTrapHover()
    {
        if (_trap == null || !TrapArmed) { _trapHover!.Stop(); return; }
        if (!_trap.Active || _trap.Springing) return;
        var p = _body.Pointer();
        var size = TrapWindow.PictureSize * BodySprite.ArtScale;
        var foot = _trap.Foot;
        var over = Math.Abs(p.X - foot.X) <= size / 2 && p.Y <= foot.Y && p.Y >= foot.Y - size;
        if (!over) { _trapHoverReady = true; return; }
        if (_trapHoverReady) SpringTrap(_sensor.TryGetBounds(_trapOn, out var now) ? now : _trapRect, p);
    }

    bool RigTrap(TrapKind kind)
    {
        var on = _body.Perch;
        if (!_sensor.TryGetBounds(on, out var rect)) return false;
        // beside her, on whichever side has more of the window
        var aside = (int)(56 * BodySprite.ArtScale);
        var x = _body.CentreX - rect.X;
        var offset = x > rect.Width / 2 ? x - aside : x + aside;
        offset = Math.Clamp(offset, 24, Math.Max(24, rect.Width - 24));
        var started = _body.Tinker(1.6, () =>
        {
            if (TrapArmed || !_sensor.TryGetBounds(on, out var now)) return;
            (_trapOn, _trapRect, _trapOffset, _trapArmedKind, _trapSince) = (on, now, offset, kind.Id, Seconds());
            _trap!.Arm(kind.Id, TrapFoot(now));
            _trapHoverReady = false;
            if (kind.Ranged) _sensor.SetClickWatch(true);
            else _trapHover!.Start();
            GetTree().CreateTimer(1.4).Timeout += LeaveTrap;          // a moment to admire it first
            SayWithFace(TrapLine(kind.Rig), "dig_keep");
            Changed?.Invoke();
        });
        return started;
    }

    void OnTrapWindowMoved(WindowId id)
    {
        if (id != _trapOn || !_sensor.TryGetBounds(id, out var now)) return;
        // a nudge of a pixel or two is not "moving the window"
        if (Math.Abs(now.X - _trapRect.X) + Math.Abs(now.Y - _trapRect.Y) + Math.Abs(now.Width - _trapRect.Width) < 12) return;
        SpringTrap(now);
    }

    void OnTrapWindowGone(WindowId id)
    {
        if (id == _trapOn) SpringTrap(_trapRect);
    }

    void SpringTrap(DesktopRect rect, Vector2I? poked = null)
    {
        if (_trap == null || !TrapArmed) return;
        var kind = _trapKinds.First(k => k.Id == _trapArmedKind);
        // on the window as it went, or (it closed under her) already on her way down from it
        var caught = !_body.Asleep && (_body.Perch == _trapOn || (_body.State == BodyController.BodyState.Falling && _body.HeadPoint.Y < rect.Y
            && _body.CentreX >= rect.X && _body.CentreX <= rect.Right));
        _trapOn = WindowId.None;
        _sensor.SetClickWatch(false);
        _trapDone = Seconds();
        _trapOffset = Math.Clamp(_trapOffset, 0, Math.Max(0, rect.Width));
        var foot = TrapFoot(rect);
        var ground = _body.UsableRect().End.Y;
        var head = _body.HeadPoint;
        var side = _rng.Randf() < 0.5f ? -1 : 1;
        // thrown with nothing to aim at it goes for the pointer, or a long way to one side
        var pointer = _body.Pointer();
        var target = caught ? (Vector2)head : poked is { } at ? (Vector2)at
            : !kind.Ranged ? new Vector2(foot.X + side * 70, foot.Y + 160)
            : TrapFarEnough(pointer, foot) ? (Vector2)pointer : new Vector2(foot.X + side * TrapRange * 1.6f * BodySprite.ArtScale, foot.Y + 160);
        if (!_trap.Active) _trap.Arm(kind.Id, foot);
        _trap.Spring(foot, target, ground);
        LastTrapCaughtHer = caught;
        LastTrapLine = TrapLine(caught ? kind.Caught : poked != null ? kind.Poked : kind.Delighted);
        if (caught) _body.StartTumble(new Vector2(side * 260f, -420f), side * 7f);
        SayWithFace(LastTrapLine, caught ? "dig_junk" : "dig_legendary");
        if (!caught) _body.LevelUp(Finds.LevelColour, 3, 3);
        Changed?.Invoke();
    }

    void PackTrap(bool say)
    {
        var was = TrapArmed;
        _trapOn = WindowId.None;
        _sensor.SetClickWatch(false);
        _trapDone = Seconds();
        _trap?.PutAway();
        if (was && say) SayWithFace(TrapLine(_trapPacked), "dig_toss");
        Changed?.Invoke();
    }

    // ---- debug ----

    /// <summary>Debug: she rigs one now ("" = either). Standing on the ground she first hops onto the last window used.</summary>
    public string DebugTrap(string id = "")
    {
        if (_trap == null || _trapKinds.Count == 0) return "no traps in this mode";
        var kind = _trapKinds.FirstOrDefault(k => k.Id == id) ?? _trapKinds[_rng.RandiRange(0, _trapKinds.Count - 1)];
        if (TrapArmed) PackTrap(false);
        _trap.PutAway();
        if (_body.State == BodyController.BodyState.Ground && !LastForeign.IsNone && _body.PerchOn(LastForeign, true))
            return "she hops onto the last window you used: press again when she has landed";
        var why = TrapBlocked();
        if (why.Length > 0) return "she does not: " + why;
        return RigTrap(kind) ? $"she rigs the {kind.Id}: now move or close that window, or {(kind.Ranged ? "click in it away from the trap" : "point at the trap")}" : "she cannot right now";
    }

    /// <summary>Debug: she takes the trap down.</summary>
    public string DebugPackTrap()
    {
        if (!TrapArmed) return "no trap is set";
        PackTrap(true);
        return "she takes it down";
    }
}
