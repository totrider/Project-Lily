using System;
using System.Linq;
using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// Mischief with the pointer. Cheeky: she walks up to it and pokes it away. Gremlin: she sometimes steals it instead, holding it
/// in her hand and walking off with it for a few seconds. Only while she stands idle on the ground, never with a fullscreen
/// window in front, never longer than <see cref="StealMaxSeconds"/>, and any click or the Escape key takes the pointer back at
/// once. Event-driven: one one-shot timer for the next attempt, tweens only while it happens.
/// </summary>
public partial class Brain
{
    /// <summary>The longest she holds the pointer (seconds).</summary>
    public double StealMaxSeconds { get; set; } = 12;
    /// <summary>Gremlin: the chance an attempt is a theft rather than a poke.</summary>
    public double StealChance { get; set; } = 0.6;

    /// <summary>How close (horizontally) she gets to the pointer before she pokes or grabs it, and how long she chases it.</summary>
    public int ReachPixels { get; set; } = 220;
    /// <summary>The highest pointer she will leap for and how much faster than a walk she runs off with it.</summary>
    public float RunOffSpeed { get; set; } = 2.6f;
    /// <summary>The chance that she gets away with the pointer by her claw line (up onto a window, or a swing from the ceiling) instead of running.</summary>
    public double HookGetawayChance { get; set; } = 0.3;
    public double ChaseMaxSeconds { get; set; } = 20;
    /// <summary>Landed on a window with the pointer: the chance she gets away by the claw line from there (otherwise she drops to the ground and runs).</summary>
    public double PerchHookGetawayChance { get; set; } = 0.5;

    Timer _mischief = null!;
    Tween? _stealTween;
    Timer _stealCap = null!;
    bool _busy, _holding;
    int _attempt;       // counts the attempts: a step of an older one that comes late is dropped

    // ---- urges: what makes her feel alive rather than clockwork ----
    //
    // Each kind of mischief has an urge that builds up over time at a rate that wobbles from one check to the next, and a threshold that is
    // drawn anew each time she acts. When the urge passes its threshold (and nothing forbids it) she does it, and the urge falls back to a
    // random low value. What she sees you do adds to the matching urge: typing makes her want to disturb the typist, switching windows
    // stirs her up, being ignored makes the gremlin restless. So the time between two mischiefs is never the same, and it is shorter
    // when you give her a reason.

    sealed class Urge
    {
        public double Value, Threshold = 1, PerMinute;
    }

    readonly System.Collections.Generic.Dictionary<string, Urge> _urges = new();
    double _lastUrgeCheck, _lastAttempt = -1e9;

    /// <summary>How often she thinks about it (seconds, a range), the shortest gap between two acts, and a factor on how fast urges build (1 = normal).</summary>
    public (double Min, double Max) UrgeCheckSeconds { get; set; } = (15, 40);
    public double MinGapSeconds { get; set; } = 90;
    public double UrgeScale { get; set; } = 1;

    void NewUrge(string name, double perMinute)
    {
        _urges[name] = new Urge { PerMinute = perMinute, Value = _rng.RandfRange(0f, 0.3f), Threshold = _rng.RandfRange(0.7f, 1.3f) };
    }

    /// <summary>Something she saw gives an urge a push (typing, a window change, being ignored...).</summary>
    public void Bump(string urge, double amount)
    {
        if (_urges.TryGetValue(urge, out var u)) u.Value += amount;
    }

    /// <summary>For the debug window: how strong each urge is against its threshold.</summary>
    public string UrgeSummary()
    {
        var parts = new System.Collections.Generic.List<string>();
        foreach (var (name, u) in _urges) parts.Add($"{name} {u.Value / u.Threshold:P0}");
        return "urges: " + string.Join(", ", parts);
    }

    void InitMischief()
    {
        NewUrge("poke", 0.14);
        NewUrge("steal", 0.08);
        NewUrge("spar", 0.05);
        _lastUrgeCheck = Seconds();
        _mischief = new Timer { OneShot = true };
        AddChild(_mischief);
        _mischief.Timeout += CheckUrges;
        _stealCap = new Timer { OneShot = true };
        AddChild(_stealCap);
        _stealCap.Timeout += LetGo;
        _sensor.CursorGrabEnded += OnCursorTaken;
        SetProcess(false);                                   // the frame step is only for a cord that is out (Brain.Sucker.cs)
        ScheduleMischief();
    }

    void ExitMischief()
    {
        _sensor.CursorGrabEnded -= OnCursorTaken;
        CancelShot();
        EndFling();
        _sensor.SetCursorGrab(false);
    }

    void ScheduleMischief() => _mischief.Start(_rng.RandfRange((float)UrgeCheckSeconds.Min, (float)UrgeCheckSeconds.Max));

    /// <summary>The urges grow a little; if one has passed its threshold and she may, she acts on it.</summary>
    public void CheckUrges()
    {
        ScheduleMischief();
        var now = Seconds();
        var minutes = Math.Max(0, now - _lastUrgeCheck) / 60.0;
        _lastUrgeCheck = now;
        if ((!Pesters || StreamerOn) && !Arrows.AnyFor(ArrowsAs, SpecialArrowChance)) return;
        var mood = StreamerOn ? 0.4 : Mischief == "gremlin" ? 1.0 : Pesters ? 0.8 : 0.4;      // angelic only sends a gift now and then
        foreach (var (name, u) in _urges)
        {
            if (name == "steal" && (Mischief != "gremlin" || StreamerOn)) continue;
            if (name == "spar" && (!Pesters || StreamerOn)) continue;
            u.Value += u.PerMinute * minutes * UrgeScale * MoodLean("urge") * mood * _rng.RandfRange(0.5f, 1.6f);
        }
        if (now - _lastAttempt < MinGapSeconds || ThiefLoot != null) return;      // a thief has all her attention
        // the one furthest past its threshold goes first, with a little chance for another to cut in
        string? pick = null;
        var best = 0.0;
        foreach (var (name, u) in _urges)
        {
            if (name == "steal" && (Mischief != "gremlin" || StreamerOn)) continue;
            if (name == "spar" && (!Pesters || StreamerOn || MeleeWeapons(false).Count == 0)) continue;
            var over = u.Value / u.Threshold * _rng.RandfRange(0.85f, 1.15f);
            if (over >= 1 && over > best) { best = over; pick = name; }
        }
        if (pick == null) return;
        var started = pick == "spar" ? TryMelee() : TryMischief(pick == "steal");
        if (started.StartsWith("she does not") || started.StartsWith("she cannot")) return;      // not now: the urge stays and she tries again next time
        _lastAttempt = now;
        MoodDid(pick);                              // her own idea: it costs her, and it was fun
        var u2 = _urges[pick];
        u2.Value = _rng.RandfRange(0f, 0.35f);
        u2.Threshold = _rng.RandfRange(0.7f, 1.3f);
        foreach (var (name, other) in _urges) if (name != pick) other.Value *= 0.7;
    }

    /// <summary>Why she may not, or "" if she may.</summary>
    string MischiefBlocked(bool steal)
    {
        if (Active == null) return "contract not signed (tick 'pretend' in the debug window)";
        if (steal && StreamerOn) return "streamer mode is on: she leaves the pointer alone";
        if (steal && Mischief != "gremlin") return "stealing needs mischief at Gremlin";
        // angelic does not pester, but may have arrows of her own (a heart: a gift that leaves the pointer alone)
        var hers = _forceKind != null ? _forceAnyone || (Arrows.Get(_forceKind)?.Weight(ArrowsAs) ?? 0) > 0 : Arrows.AnyFor(ArrowsAs, SpecialArrowChance);
        if (StreamerOn && !hers) return "streamer mode is on: only arrows that leave the pointer alone";
        if (!Pesters && (steal || !hers)) return "mischief is Angelic";
        if (_busy || CordOut || PointerStuck || PointerFlung) return "she is already busy with it";
        if (!_body.CanAct) return "she is busy (in the air, carried, hidden or already doing something)";
        var p = _body.Pointer();
        var usable = _body.UsableRect();
        if (_sensor.IsFullscreen(_sensor.GetForeground())) return "a fullscreen window is in front";     // a game or a video, not a maximized window
        return "";
    }

    /// <summary>The monitor the pointer is on, or null if it is on her own.</summary>
    Rect2I? OtherScreenOfPointer()
    {
        var p = _body.Pointer();
        var here = _body.UsableRect();
        if (p.X >= here.Position.X && p.X < here.End.X) return null;
        foreach (var s in _body.Screens()) if (p.X >= s.Position.X && p.X < s.End.X) return s;
        return null;
    }

    /// <summary>Goes after the pointer (or shoots at it). Returns what happened, in words.</summary>
    public string TryMischief(bool steal)
    {
        var why = MischiefBlocked(steal);
        if (why.Length > 0) return "she does not: " + why;
        _busy = true;
        _holding = false;
        _holdCoinsSure = false;
        _attempt++;
        return Approach(steal, 0) ? (steal ? "she goes after your pointer to steal it" : "she goes to a firing spot to shoot at your pointer") : "she cannot move now";
    }

    /// <summary>How far (px) she will leap at a pointer from where she stands on a window; farther away she first climbs down.</summary>
    public int LeapRange { get; set; } = 1100;

    /// <summary>How fast she goes after the pointer to steal it (times her walking speed).</summary>
    public float StealApproachSpeed { get; set; } = 3f;
    /// <summary>
    /// A pointer at least this far away (px, sideways): she swings most of the way on the claw line instead of running, with this
    /// chance (1 = whenever the line can be shot; running that far, across a monitor or two, takes her a quarter of a minute).
    /// </summary>
    public int HookApproachDistance { get; set; } = 1000;
    public double HookApproachChance { get; set; } = 1.0;

    /// <summary>
    /// A pointer at least this far away (px, sideways) she may go for with a swing that passes it, snatching it on the way
    /// (<see cref="BodyController.SwingGrab"/>), with this chance; otherwise she runs up and leaps. The long swings of
    /// <see cref="HookApproachDistance"/> always snatch if they can.
    /// </summary>
    public int SwingGrabDistance { get; set; } = 500;
    public double SwingGrabChance { get; set; } = 0.6;
    bool _forceSwing;       // debug: this theft is by a swing
    bool _forcePounce;      // debug: by a swing on which she does not snatch it, but springs at it out of the air or as she lands

    bool Approach(bool steal, int hops)
    {
        // a thief goes to wherever the pointer is: when it is on another monitor she runs over and jumps across first (an arrow does not need to)
        var attempt = _attempt;
        var swung = false;
        void Swung() { swung = true; Next(); }                // off the claw line: if the pointer is in reach she springs at it at once
        void Next()
        {
            if (!_busy || attempt != _attempt) return;
            if (_body.Tumbling)                               // the swing threw her down hard: she carries on once she is on her feet
            {
                void Up() { _body.TumbleEnded -= Up; Next(); }
                _body.TumbleEnded += Up;
                return;
            }
            if (_holding) { CarryOff(); return; }             // she snatched it on the way: off with it
            if (swung && _body.PounceInReach(_body.Pointer())) { Arrived(true, pounce: true); return; }
            if (!Approach(true, hops + 1)) _busy = false;
        }
        var grab = new BodyController.SwingGrab(_body.Pointer,
            () => { if (_busy && attempt == _attempt) Snatched(_remarks.StealSwingSay); },
            () =>
            {
                if (attempt != _attempt) return;
                if (_holding) EndSteal(true, settle: false);
                _busy = false;
            },
            () => { if (_busy && attempt == _attempt) Arrived(true, pounce: true); },
            Snatch: !_forcePounce);
        if (steal && _forcePounce)
        {
            _forcePounce = false;
            if (_body.HookSwingTo(_body.Pointer().X, Swung, grab)) return true;
            _busy = false;
            return false;
        }
        if (steal && _forceSwing)
        {
            _forceSwing = false;
            if (_body.HookSwingTo(_body.Pointer().X, Swung, grab, onlyIfReached: true)) return true;
            _busy = false;
            return false;
        }
        var away = Math.Abs(_body.Pointer().X - _body.CentreX);
        if (_body.State == BodyController.BodyState.Perched)
        {
            // standing or sitting on a window: she shoots from right there, and leaps off it at a pointer within her leap's range.
            // Farther away than that a leap would be a flight across the desktop: she takes the claw line toward it, or climbs down first.
            if (!steal || away <= LeapRange * Lily.Body.BodySprite.UiFactor || hops >= 4) { Arrived(steal); return true; }
            if (_body.HookSwingTo(_body.Pointer().X, Swung, grab)) return true;
            if (_body.DropDown(landed => { if (landed) Next(); else if (attempt == _attempt) _busy = false; })) return true;
            _busy = false;
            return false;
        }
        // a long way off (the far side of her screen, or another monitor): she takes the claw line and swings most of the way
        if (steal && hops < 4 && away >= HookApproachDistance && _rng.Randf() < HookApproachChance
            && _body.HookSwingTo(_body.Pointer().X, Swung, grab)) return true;
        // nearer by: now and then she swings past it and picks it up on the way
        if (steal && hops < 4 && away >= SwingGrabDistance && _rng.Randf() < SwingGrabChance
            && _body.HookSwingTo(_body.Pointer().X, Swung, grab, onlyIfReached: true)) return true;
        if (steal && hops < 4 && OtherScreenOfPointer() is { } there)
        {
            // (if the pointer comes over to her side while she runs for the edge, she drops the crossing and goes for it here)
            if (_body.CrossToScreen(there, StealApproachSpeed, Next, () => OtherScreenOfPointer() == null)) return true;
            _busy = false;
            return false;
        }
        // steal: toward the pointer until it is within reach. Bow: she walks to a firing spot (see FiringSpot) and shoots from there,
        // however far the pointer is, even on another monitor.
        var spot = steal ? 0 : FiringSpot();
        Func<int> goal = steal ? () => _body.Pointer().X : () => spot;
        if (!_body.Chase(goal, steal ? ReachPixels * Lily.Body.BodySprite.UiFactor : 6, ChaseMaxSeconds, null, ok => { if (ok) Arrived(steal); else _busy = false; }, endInSide: true, speed: steal ? StealApproachSpeed : 1f))
        { _busy = false; return false; }
        return true;
    }

    /// <summary>She is where she wants to be: she shoots, or springs at the pointer (<paramref name="pounce"/>: straight out of a swing).</summary>
    void Arrived(bool steal, bool pounce = false)
    {
        if (!_busy) return;
        var p = _body.Pointer();
        if (steal && !pounce && _body.State != BodyController.BodyState.Perched && Math.Abs(p.X - _body.CentreX) > ReachPixels * Lily.Body.BodySprite.UiFactor * 2) { _busy = false; _body.AbortWalk(); return; }    // it slipped out of reach (the screen's edge)
        if (!steal)
        {
            ShootAtPointer(0);
            return;
        }
        _holding = true;
        _sensor.SetCursorGrab(true);
        _body.LeapSpeed = _rng.RandfRange(1100f, 1700f);               // every try is a little different: sometimes quick, sometimes not quite
        _body.LeapSteerSeconds = _rng.RandfRange(0.8f, 1.4f);
        if (pounce || _body.State == BodyController.BodyState.Perched)   // a long leap (from a window, off a swing): faster and steered for as long as it takes
        {
            var far = (double)Math.Abs(p.X - _body.CentreX);
            _body.LeapSpeed = Math.Max(_body.LeapSpeed, 1500f);
            _body.LeapSteerSeconds = Math.Max(_body.LeapSteerSeconds, far / (_body.LeapSpeed * Lily.Body.BodySprite.UiFactor) * 1.5 + 0.3);
        }
        // she springs at the pointer and steers at it; if she gets hold she drags it down as she falls, then runs off with it
        var leaped = _body.Leap(() => _body.Pointer(), g => _sensor.MoveCursor(g.X, g.Y), (grabbed, onGround) =>
        {
            if (!_holding) return;
            if (grabbed) { _stealCap.Start(StealMaxSeconds); CarryOff(); return; }      // on the ground or on a window: she makes off with it
            EndSteal(false, _remarks.StealMissSay, "steal_miss");
        });
        if (!leaped) { _holding = false; _busy = false; _sensor.SetCursorGrab(false); _body.AbortWalk(); return; }
        Say(_remarks.StealSay, on: "steal");
        Face("steal_start");
    }

    // ---- the bow ----

    /// <summary>Chance the arrow misses (it sticks in the screen where it flies and fades).</summary>
    public double MissChance { get; set; } = 0.25;
    /// <summary>How fast the arrow flies (px/s), how far a hit flicks the pointer off the tip, and how long that takes.</summary>
    public float ArrowSpeed { get; set; } = 1600f;
    public float FlickPixels { get; set; } = 170f;
    public double FlickSeconds { get; set; } = 0.35;

    /// <summary>The kinds of arrow she has (assets/data/arrows.json).</summary>
    public ArrowKinds Arrows { get; set; } = ArrowKinds.Load();
    /// <summary>Chance a shot is one of the special arrows rather than the plain one (which one: by their weights). 0 = plain arrows only.</summary>
    public double SpecialArrowChance { get; set; } = 0.25;

    string? _forceKind;     // debug: this act's arrow is this kind; null = the dice decide
    bool _forceAnyone;      // debug: whatever the mischief choice
    ArrowKind _kind = new();
    ArrowWindow? _arrow;
    /// <summary>The arrow's window, once she has shot one (for the quiet test).</summary>
    public ArrowWindow? Arrow => _arrow;
    /// <summary>The other two arrows of a split one (their windows are made when first needed and kept).</summary>
    readonly System.Collections.Generic.List<ArrowWindow> _moreArrows = new();
    /// <summary>How many arrows are in the air right now, and what the last one did: "hit", "miss" or "self" (it came back at her).</summary>
    public int ArrowsFlying => (_arrow is { Flying: true } ? 1 : 0) + _moreArrows.FindAll(w => w.Flying).Count;
    public string LastArrowEvent { get; private set; } = "";
    /// <summary>How many of the extra arrow windows are showing a burst right now (a firework's further bangs, a portal's far end).</summary>
    public int BangsNow => _moreArrows.FindAll(w => w.Bursting).Count;

    ArrowWindow MoreArrow(int i)
    {
        while (_moreArrows.Count <= i) _moreArrows.Add(MakeArrow());
        return _moreArrows[i];
    }
    Tween? _flick;

    /// <summary>
    /// How she picks where to shoot from: mostly she stays or shuffles a bit; now and then she goes somewhere "better" (toward an edge, or to
    /// a distance she fancies, or far enough back that a high pointer is not too steep); sometimes she shoots from really far away. Never the
    /// same twice. <see cref="FarShotChance"/> scales how often she goes anywhere at all.
    /// </summary>
    public double FarShotChance { get; set; } = 0.6;
    public int FarShotWalk { get; set; } = 900;

    int FiringSpot()
    {
        var c = _body.CentreX;
        var usable = _body.UsableRect();
        var half = _body.WindowWidth / 2;
        var p = _body.Pointer();
        var lo = usable.Position.X + half + 10;
        var hi = usable.End.X - half - 10;
        if (FarShotChance <= 0) return c;
        var roll = _rng.Randf() / (FarShotChance + 0.4);       // a smaller FarShotChance means more standing still
        int spot;
        if (roll < 0.40) return c;                                              // right here
        if (roll < 0.62) spot = c + _rng.RandiRange(-350, 350);                 // a little shuffle
        else if (roll < 0.80)                                                   // toward one edge, some of the way
        {
            var edge = _rng.Randf() < 0.5f ? lo : hi;
            spot = (int)Mathf.Lerp(c, edge, _rng.RandfRange(0.3f, 1f));
        }
        else                                                                    // to some distance from the pointer that she fancies
        {
            var d = _rng.RandiRange(250, 1400);
            spot = p.X > c ? p.X - d : p.X + d;
        }
        // a pointer high above her is steep to shoot at: she backs off a little so the arrow flies flatter
        var up = Math.Max(0, usable.End.Y - BodySprite.FeetY - p.Y);
        if (up > 500 && Math.Abs(p.X - spot) < up * 0.8 && _rng.Randf() < 0.7f) spot = p.X > c ? (int)(p.X - up) : (int)(p.X + up);
        return Math.Clamp(Math.Clamp(spot, lo, hi), c - FarShotWalk, c + FarShotWalk);
    }

    /// <summary>
    /// A volley: after an arrow she may send another straight away, the bow staying out. The chance of a second one is
    /// <see cref="NextArrowChance"/>, and each arrow after that is <see cref="NextArrowFalloff"/> times as likely as the one before
    /// (0.4, 0.28, 0.2, 0.14: two arrows are common, five about one volley in 300), never more than <see cref="MaxArrows"/>.
    /// Only plain arrows: a magic arrow is shot alone.
    /// </summary>
    public double NextArrowChance { get; set; } = 0.4;
    public double NextArrowFalloff { get; set; } = 0.7;
    public int MaxArrows { get; set; } = 5;

    void ShootAtPointer(int shot)
    {
        var kind = Arrows.Get(_forceKind) ?? Arrows.Pick(ArrowsAs, PartyArrowChance, _rng, PartyArrowFavour);      // decided before she draws: the arrow on the string shows it
        if (kind is { Gems: true }) kind = GemArrow(kind, any: _forceKind != null) ?? (Arrows.Plain.Weight(ArrowsAs) > 0 ? Arrows.Plain : null);
        if (kind == null) { _busy = false; EndForce(); _body.AbortWalk(); return; }
        _kind = kind;
        _body.DrawSeconds = _rng.RandfRange(0.45f, 0.95f);              // sometimes a quick snap shot, sometimes a long careful aim
        _body.AimHoldSeconds = _rng.RandfRange(0.12f, 0.7f);
        _body.ArrowKind = _kind.Id;
        if (_kind.Flight == "sucker") BeginCord(_kind);                 // the cord's window gets ready while she draws
        if (_kind.Lines.Length == 0 && !_bubble.Showing) SayReference("aim", AimSayChance, seconds: 1.6);       // a nod as she draws the bow
        var arrows = 1;
        var ok = _body.Shoot(() => { var q = _body.Pointer(); return new Vector2(q.X, q.Y); }, FireArrow, () =>
            {
                _body.HurryBow = false;
                EndForce();
                if (_holding) { CarryOff(); return; }                     // she took the pointer off the cord: away with it
                _busy = false;
            },
            again: () =>
            {
                if (!_kind.Volley) return false;                          // a special arrow is shot alone
                if (!_busy || arrows >= MaxArrows || _rng.Randf() >= NextArrowChance * Math.Pow(NextArrowFalloff, arrows - 1)) return false;
                arrows++;
                _body.DrawSeconds = _rng.RandfRange(0.3f, 0.6f);          // the follow-ups are quicker: she is already aiming
                _body.AimHoldSeconds = _rng.RandfRange(0.05f, 0.3f);
                _kind = Arrows.Plain;                                     // and plain: a special arrow is never part of a volley
                _body.ArrowKind = _kind.Id;
                return true;
            }, hold: HoldForCord);
        if (!ok) { _busy = false; EndForce(); EndCord("", quiet: true); _body.AbortWalk(); }
    }

    /// <summary>The gem on the last gem-tipped arrow (a find's id).</summary>
    public string LastGemArrow { get; private set; } = "";

    /// <summary>
    /// The gem-tipped arrow for this shot: one of the gems she has kept is strapped on as its tip (<paramref name="any"/>: any gem at all, for the
    /// debug button when she has none). The stone decides the colours, and its rarity how much the arrow does. Null: she has no gem.
    /// The gem is never used up, hit or miss (so what she is saving for is safe), and a hit pays by what the shop asks for such a gem.
    /// </summary>
    ArrowKind? GemArrow(ArrowKind kind, bool any)
    {
        if (_body.Bow is not { } bow) return null;
        if ((_forceGem != null ? Finds.ById(_forceGem) : null) is not { Gem: true } gem) gem = PickGem(any)!;
        if (gem == null || BodySprite.FindPicture(gem.Id) == null) return null;
        var ex = Finds.Excitement(gem);                                   // 0 common ... 4 legendary
        // the arrow is put together from the gem's own picture, strapped to a shaft (no picture of its own to draw)
        if (bow.StrapOn(gem.Id, BodySprite.FindPicture(gem.Id)!) is not { } strapped) return null;
        var tones = strapped.Tones ?? new[] { Colors.White };
        string[] Named(string[] lines) => lines.Select(l => l.Replace("{name}", gem.Name).Replace("{a}", gem.A)).ToArray();
        var k = kind.Clone();
        k.Id = "gem_" + gem.Id;
        k.Gems = false;
        k.Trail = new ArrowFx { Tones = tones, Shape = "star", Every = 20f - 2.5f * ex };
        k.Burst = new ArrowFx { Tones = tones, Shape = "star", Count = 12 + 5 * ex, Ring = ex >= 2 };
        k.Flick = kind.Flick * (1f + 0.15f * ex);
        if (ex >= 3) k.Linger = 2.5f;
        if (ex >= 4) { k.Flight = "homing"; k.Speed = 0.8f; }
        k.Coins = GemPay(kind, gem);
        k.Lines = Named(kind.Lines); k.HitLines = Named(kind.HitLines); k.MissLines = Named(kind.MissLines);
        LastGemArrow = gem.Id;
        return k;
    }

    /// <summary>Which of her gems goes on the arrow: the rarity by its share of the finds, among those she has, so the precious ones stay a
    /// treat; then one of that rarity. <paramref name="any"/>: of all there are when she has none. Null: no gem.</summary>
    public Finds.Find? PickGem(bool any = false)
    {
        var gems = Finds.All.Where(f => f.Gem && BodySprite.FindPicture(f.Id) != null).ToList();
        var pool = gems.Where(f => Collection.Count(f.Id) > 0).ToList();
        if (pool.Count == 0 && any) pool = gems;
        if (pool.Count == 0) return null;
        var tiers = pool.Select(f => f.Rarity).Distinct().ToList();
        var at = _rng.Randf() * tiers.Sum(t => Finds.Rarities[t].Chance);
        var tier = tiers[^1];
        foreach (var t in tiers)
            if ((at -= Finds.Rarities[t].Chance) <= 0) { tier = t; break; }
        var of = pool.Where(f => f.Rarity == tier).ToList();
        return of[_rng.RandiRange(0, of.Count - 1)];
    }

    /// <summary>What a hit with this gem knocks off the pointer (copper): a share of its price in the shop.</summary>
    public (int Least, int Most)? GemPay(ArrowKind kind, Finds.Find gem) =>
        kind.GemPay is { } share && Shop.Data.Rarities.TryGetValue(Finds.RarityOf(gem).Id, out var terms)
            ? (terms.Price * share.Least / 100, terms.Price * share.Most / 100) : null;

    string? _forceGem;      // debug: the gem arrow carries this gem; null = one of hers at random
    void EndForce() { _forceReelSteal = false; _forceKind = null; _forceAnyone = false; _forceGem = null; }

    void FireArrow()
    {
        _arrow ??= MakeArrow();
        var kind = _kind;
        _arrow.Use(kind);
        Vector2 Pointer() => new(_body.Pointer().X, _body.Pointer().Y);
        var p = Pointer();
        var from = _body.ArrowOrigin;
        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _arrow.GetWindowId()));
        var speed = Math.Clamp(from.DistanceTo(p) / 0.8f, ArrowSpeed, 6000f) * kind.Speed;
        void Hit(Vector2 dir)
        {
            DropCoins(kind.Coins, kind.Id.StartsWith("gem_") ? "gem arrow" : "coin arrow");
            if (kind.Stick > 0) { StickPointer(kind, dir); return; }      // it glues the pointer down instead
            var at = _arrow.Position2;
            for (var i = 0; i < kind.MoreBursts.Length; i++) BangLater(i, at, kind.MoreBursts[i]);
            // what a hit does: sparkles that stay on the pointer, or a burst, or the arrow just goes; and the pointer is knocked away, or not
            if (kind.Linger > 0) _arrow.Linger(kind.Linger, Pointer);
            if (kind.Burst != null) _arrow.Burst(dir); else if (kind.Linger <= 0) _arrow.Stop();
            if (kind.Flick > 0) Flick(dir, kind.Flick);
            if (kind.Teleport > 0) { ThroughPortal(kind, dir); return; }
            if (kind.HitLines.Length > 0) Say(kind.HitLines); else if (kind.Lines.Length == 0) Say(_remarks.PokeSay, on: "poke");
            if (Pesters) Face("poke_hit");
            LastArrowEvent = "hit";
            Practise(Skills.Combat, "hit");
        }
        void MissSay()
        {
            if (kind.MissLines.Length > 0) Say(kind.MissLines); else Say(_remarks.PokeMissSay, on: "poke_miss");
        }
        void Missed(Vector2 _)
        {
            LastArrowEvent = "miss";
            if (Pesters) { MissSay(); Face("poke_miss"); }
            ArrowSpent(kind);
        }
        if (kind.Lines.Length > 0) Say(kind.Lines);
        switch (kind.Flight)
        {
            case "homing":                                  // it follows the pointer however it moves: it cannot miss
                _arrow.Fire(from, Pointer, speed, Hit);
                return;
            case "bounce":                                  // straight where she aimed, and back off the edges of the monitors
            case "corkscrew":                               // straight where she aimed, weaving: whether it hits is anyone's guess
                _arrow.Fire(from, Pointer, speed, Hit, commitRange: 1e6f, hitRadius: _rng.RandfRange(38f, 52f), bounds: ScreensBounds(), missed: Missed);
                return;
            case "note":
            {
                // it is not shot at the pointer but beside it: it sticks in the screen there and the slip of paper unrolls
                var spot = p + new Vector2((_rng.Randf() < 0.5f ? -1 : 1) * _rng.RandfRange(46f, 80f), _rng.RandfRange(-36f, 36f));
                var b = ScreensBounds().Grow(-30f);
                spot = new Vector2(Mathf.Clamp(spot.X, b.Position.X, b.End.X), Mathf.Clamp(spot.Y, b.Position.Y, b.End.Y));
                var notes = ArrowsAs == "angelic" && kind.NotesAngelic.Length > 0 ? kind.NotesAngelic : kind.Notes;
                _arrow.Fire(from, () => spot, speed, _ =>
                {
                    var text = notes.Length > 0 ? notes[_rng.RandiRange(0, notes.Length - 1)] : "hi.";
                    _arrow.ShowNote(_bubble.Fill != null ? _bubble.Fill(text) : text, kind.NoteSeconds);
                    LastArrowEvent = "note";
                });
                return;
            }
            case "sucker":                                  // on a cord: it sticks to the pointer and she reels it in
                FireSucker(kind, from, speed);
                return;
            case "split":
            {
                // one arrow, dead on; part of the way there it comes apart into three that fan out: stepping aside walks into another
                var hits = 0;
                var left = 3;
                void OneHit(ArrowWindow w, Vector2 dir)
                {
                    left--;
                    if (hits++ > 0) { w.Stop(); return; }                 // the pointer has already been knocked away
                    Hit(dir);
                    if (w != _arrow) w.Stop();
                }
                void OneMiss(ArrowWindow w)
                {
                    w.FadeOut(0.8);
                    if (--left == 0 && hits == 0) Missed(Vector2.Zero);    // all three went wide
                }
                var radius = _rng.RandfRange(34f, 46f);
                var bounds = ScreensBounds();
                _arrow.MarkAfter = Mathf.Clamp(from.DistanceTo(p) * _rng.RandfRange(0.3f, 0.5f), 120f, 520f);
                _arrow.Marked = (at, dir) =>
                {
                    _arrow.SwapArt("splinter");
                    for (var i = 0; i < 2; i++)
                    {
                        var w = MoreArrow(i);
                        w.Use(kind);
                        w.Kind = "splinter";
                        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, w.GetWindowId()));
                        var fan = Mathf.DegToRad(kind.Fan * _rng.RandfRange(0.8f, 1.25f)) * (i == 0 ? -1 : 1);
                        w.Fire(at, Pointer, speed, d => OneHit(w, d), commitRange: 1e6f, hitRadius: radius, bounds: bounds, missed: _ => OneMiss(w), heading: dir.Rotated(fan));
                    }
                };
                _arrow.Fire(from, Pointer, speed, d => OneHit(_arrow, d), commitRange: 1e6f, hitRadius: radius, bounds: bounds, missed: _ => OneMiss(_arrow));
                return;
            }
            case "boomerang":
            {
                // she aims beside the pointer; it goes past, comes round, and then it is the pointer's turn from behind. Or hers.
                var line = p - from;
                var side = new Vector2(-line.Y, line.X).Normalized() * (_rng.Randf() < 0.5f ? -1 : 1) * _rng.RandfRange(70f, 120f);
                var self = _shieldSure == "return" || _rng.Randf() < kind.SelfChance;
                var shield = self ? ShieldForReturn() : null;
                Func<Vector2> home = self ? () => (Vector2)_body.EyePoint : Pointer;
                _arrow.FireBoomerang(from, p + side - from, (p + side - from).Length() + _rng.RandfRange(250f, 450f), speed, home, self ? 30f : _rng.RandfRange(38f, 50f), ScreensBounds(),
                    dir =>
                    {
                        if (!self) { Hit(dir); return; }
                        if (shield != null && ReturnBlocked(shield, kind, dir)) return;
                        _arrow.Stop();                                    // it found her instead
                        LastArrowEvent = "self";
                        Say(kind.SelfLines.Length > 0 ? kind.SelfLines : _remarks.PokeMissSay);
                        Face("arrow_self");
                    }, Missed);
                return;
            }
        }
        var hit = _rng.Randf() >= MissChance * _rng.RandfRange(0.4f, 1.8f);      // sometimes she is off, sometimes dead on
        if (!hit)
        {
            // it misses: it goes on past the pointer, across the screen, until it sticks in the edge of the monitors
            var side = _rng.Randf() < 0.5f ? -1 : 1;
            var aim = p + new Vector2(_rng.RandfRange(-30, 30), side * _rng.RandfRange(70, 120));      // she misses above or below it
            MissSay();
            Face("poke_miss");
            _arrow.FireStraight(from, aim - from, speed, ScreensBounds(), _ => { LastArrowEvent = "miss"; ArrowSpent(kind); });
            return;
        }
        _arrow.Fire(from, Pointer, speed, Hit, commitRange: _rng.RandfRange(200f, 340f), hitRadius: _rng.RandfRange(34f, 48f), bounds: ScreensBounds(),
            missed: Missed, turnRate: _rng.RandfRange(0.5f, 1.1f));
    }

    /// <summary>Her arrow has come down at the edge of the monitors: it goes off there (firework, frost...) or sticks like a plain one.</summary>
    void ArrowSpent(ArrowKind kind)
    {
        if (_arrow is not { } arrow) return;
        if (!kind.Pops || kind.Burst == null) { arrow.FadeOut(0.8); return; }
        var at = arrow.Position2;
        arrow.Burst(AwayFromEdge(at));
        for (var i = 0; i < kind.MoreBursts.Length; i++) BangLater(i, at, kind.MoreBursts[i]);
    }

    /// <summary>The way back in from the edge of the monitors that <paramref name="at"/> is nearest to.</summary>
    Vector2 AwayFromEdge(Vector2 at)
    {
        var b = ScreensBounds();
        var (left, right, top, bottom) = (at.X - b.Position.X, b.End.X - at.X, at.Y - b.Position.Y, b.End.Y - at.Y);
        var nearest = Math.Min(Math.Min(left, right), Math.Min(top, bottom));
        return nearest == bottom ? Vector2.Up : nearest == top ? Vector2.Down : nearest == left ? Vector2.Right : Vector2.Left;
    }

    /// <summary>One of a firework's further bursts: a moment later, a little way off the first (never off the monitors).</summary>
    void BangLater(int i, Vector2 at, ArrowFx fx)
    {
        var a = _rng.RandfRange(0f, Mathf.Tau);
        var where = at + new Vector2(Mathf.Cos(a), Mathf.Sin(a) * 0.8f) * _rng.RandfRange(60f, 130f);
        var b = ScreensBounds().Grow(-40f);
        where = new Vector2(Mathf.Clamp(where.X, b.Position.X, b.End.X), Mathf.Clamp(where.Y, b.Position.Y, b.End.Y));
        var w = MoreArrow(i);
        var bang = CreateTween();
        bang.TweenInterval(0.16 * (i + 1) + _rng.RandfRange(0f, 0.08f));
        bang.TweenCallback(Callable.From(() =>
        {
            _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, w.GetWindowId()));
            w.BurstAt(where, Vector2.Up, fx);
        }));
    }

    /// <summary>The portal arrow hit: the pointer is gone from here and comes out of a second hole somewhere else on its screen.</summary>
    void ThroughPortal(ArrowKind kind, Vector2 dir)
    {
        HopPointer(kind.Teleport, kind.BurstOut ?? kind.Burst, dir);
        if (kind.HitLines.Length > 0) Say(kind.HitLines);
        if (Pesters) Face("poke_hit");
        LastArrowEvent = "portal";
    }

    /// <summary>The pointer is gone from where it is and comes out about <paramref name="distance"/> px away on its screen, with sparkles <paramref name="fx"/> there (the hole gun does this as well).</summary>
    Vector2 HopPointer(float distance, ArrowFx? fx, Vector2 dir)
    {
        var q = _body.Pointer();
        var rect = _body.UsableRect();
        foreach (var sc in _body.Screens()) if (sc.HasPoint(q)) rect = sc;
        var from = new Vector2(q.X, q.Y);
        var to = from;
        for (var tries = 0; tries < 12; tries++)                              // a spot about that far away that is still on the screen
        {
            var a = _rng.RandfRange(0f, Mathf.Tau);
            var c = from + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * distance * _rng.RandfRange(0.6f, 1.25f);
            to = new Vector2(Mathf.Clamp(c.X, rect.Position.X + 40, rect.End.X - 41), Mathf.Clamp(c.Y, rect.Position.Y + 40, rect.End.Y - 41));
            if (to.DistanceTo(from) >= distance * 0.45f) break;
        }
        _flick?.Kill();
        _sensor.MoveCursor((int)to.X, (int)to.Y);
        var exit = MoreArrow(0);
        _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, exit.GetWindowId()));
        if (fx != null) exit.BurstAt(to, -dir, fx);
        return to;
    }

    /// <summary>All the monitors together, as one rectangle.</summary>
    Rect2 ScreensBounds()
    {
        var rect = (Rect2)_body.UsableRect();
        foreach (var s in _body.Screens()) rect = rect.Merge(s);
        return rect;
    }

    ArrowWindow MakeArrow()
    {
        var w = new ArrowWindow(_body.Bow!.Arrows);       // she only shoots with the bow's art loaded
        AddChild(w);
        w.Prepare(Vector2I.Zero);         // shown once, never hidden again (see ArrowWindow)
        return w;
    }

    /// <summary>The arrow knocks the pointer off its tip: it flies on in the arrow's direction and slows to a stop.</summary>
    void Flick(Vector2 dir, float factor = 1f, float? highest = null)
    {
        var p = _body.Pointer();
        var from = new Vector2(p.X, p.Y);
        var to = from + dir * FlickPixels * Lily.Body.BodySprite.UiFactor * factor;
        var rect = _body.UsableRect();
        foreach (var sc in _body.Screens()) if (sc.HasPoint(p)) rect = sc;                    // the screen the pointer is on (maybe not hers)
        to = new Vector2(Mathf.Clamp(to.X, rect.Position.X + 4, rect.End.X - 5), Mathf.Clamp(to.Y, rect.Position.Y + 4, rect.End.Y - 5));
        if (highest is { } top && to.Y < top) to = new Vector2(to.X, top);                   // (not higher than whoever knocked it can follow)
        _flick?.Kill();
        _flick = CreateTween();
        _flick.TweenMethod(Callable.From<float>(t =>
        {
            var q = from.Lerp(to, t);
            _sensor.MoveCursor((int)q.X, (int)q.Y);
        }), 0f, 1f, FlickSeconds).SetTrans(Tween.TransitionType.Cubic).SetEase(Tween.EaseType.Out);
    }

    void CancelShot()
    {
        EndCord("", quiet: true);
        EndStick("", quiet: true);
        _arrow?.Stop();
        foreach (var w in _moreArrows) w.Stop();
        _flick?.Kill();
        EndForce();
    }

    // The pointer sits in her visible hand. It is kept as a place in her window plus what is left of the way into the hand, so it never
    // trails behind her however fast she goes. In the drawn animations the hand jumps from frame to frame, and in every pose change: each
    // jump is added to the way left, which shrinks away quickly (no jitter). On the claw line the hand moves smoothly: it is followed exactly.
    Vector2 _handWas, _handLeft;
    string? _handPose;

    void HoldPointer()
    {
        var p = _body.Pointer();
        _handWas = new Vector2(p.X, p.Y) - _body.WindowAt;
        _handLeft = Vector2.Zero;
        _handPose = null;
        _body.CarryUpdate = FollowHand;
    }

    void FollowHand(float dt)
    {
        if (!_holding) return;
        if (_body.Asleep) { EndSteal(false, settle: false); return; }      // hidden with it in her hand: it is free again
        var hand = _body.HandInWindow;
        var pose = _body.SmoothHandPose;
        if (pose.Length == 0 || pose != _handPose) _handLeft += _handWas - hand;
        _handPose = pose;
        _handWas = hand;
        _handLeft *= Mathf.Exp(-dt * 30f);
        var at = (_body.WindowAt + hand + _handLeft).Round();
        _sensor.MoveCursor((int)at.X, (int)at.Y);
        ShakeCoins(dt, at);
    }

    /// <summary>She got hold of the pointer without leaping for it (on a swing, or off the cord she reeled it in on): it is in her hand from now on.</summary>
    void Snatched(string[] lines)
    {
        _busy = true;
        _holding = true;
        _sensor.SetCursorGrab(true);
        _stealCap.Start(StealMaxSeconds);
        HoldPointer();
        Say(lines.Length > 0 ? lines : _remarks.StealSay, on: "steal", turn: Turn.Now);
        Face("steal_start");
    }

    /// <summary>She has the pointer and is on the ground: she gets away with it, as fast as she can, by one of three routes.</summary>
    void CarryOff()
    {
        if (!_holding) return;
        _letGoTries = 0;
        _lettingGo = false;
        HoldPointer();
        if (_body.State == BodyController.BodyState.Perched)
        {
            // she came down on a window with it: away by the claw line from up there, or down to the ground and on from there
            if (_rng.Randf() < PerchHookGetawayChance && _body.HookAway(LetGo)) return;
            if (!_body.DropDown(landed => { if (landed) CarryOff(); else EndSteal(false); })) LetGo();
            return;
        }
        if (_rng.Randf() < HookGetawayChance && _body.HookAway(LetGo)) return;       // by the claw line, pointer in her free hand
        var routes = new System.Collections.Generic.List<int> { 0, 0 };                 // 0: run along the ground (twice as likely)
        if (_body.Screens().Count > 1) routes.Add(1);                                   // 1: jump over to another monitor
        routes.Add(2);                                                                  // 2: hop up onto a window
        var route = routes[_rng.RandiRange(0, routes.Count - 1)];
        var speed = RunOffSpeed * _rng.RandfRange(0.8f, 1.15f);
        if (route == 1 && _body.CrossToScreen(null, speed, LetGo)) return;
        if (route == 2 && _body.RunToWindow(speed, LetGo)) return;
        var usable = _body.UsableRect();
        var c = _body.CentreX;
        var half = _body.WindowWidth / 2;
        var room = (Left: c - half - usable.Position.X, Right: usable.End.X - half - c);
        var dir = room.Right > room.Left ? 1 : -1;
        if (Math.Min(room.Left, room.Right) > 450 && _rng.Randf() < 0.5f) dir = -dir;
        // How far she runs varies: mostly a short dash, sometimes a medium one, rarely a long haul (toward the side with room), and
        // the longer the run, the faster she goes.
        var roll = _rng.Randf();
        int dist;
        if (roll < 0.12f) { dist = _rng.RandiRange(1000, 1900); dir = room.Right > room.Left ? 1 : -1; speed *= 1.35f; }
        else if (roll < 0.40f) { dist = _rng.RandiRange(600, 1000); speed *= 1.15f; }
        else dist = _rng.RandiRange(180, 600);
        var goal = c + dir * dist;
        // she ends the run in her side view: the toss goes on from there, and turns her to the front afterwards
        var started = _body.Chase(() => goal, 6, StealMaxSeconds, null, ok => LetGo(), endInSide: true, speed: speed);
        if (!started) LetGo();
    }

    void OnCursorTaken()
    {
        if (PointerFlung) EndFling();
        if (_holding) EndSteal(true);
        if (Reeling) EndCord("taken");
        EndStick("taken");
    }

    // ---- letting go: she tosses it away, and it drops and bounces like a thing ----

    bool _lettingGo;
    int _letGoTries;
    Tween? _fling;
    Vector2 _flingAt, _flingV;
    Vector2I _flingPut;

    /// <summary>The tossed pointer: its speed as it leaves her hand (px/s, sideways and up, ranges), its fall (px/s2), and how much of its speed a bounce keeps.</summary>
    public (float Min, float Max) FlingSide { get; set; } = (260f, 420f);
    public (float Min, float Max) FlingUp { get; set; } = (520f, 700f);
    public float FlingGravity { get; set; } = 2400f;
    public float FlingBounce { get; set; } = 0.42f;
    /// <summary>True while the pointer flies from her hand. Moving the mouse, a click or Escape ends it at once.</summary>
    public bool PointerFlung => _fling != null;

    /// <summary>She is done with the pointer: she tosses it away. In the air or busy with her hands she does so as soon as she can.</summary>
    void LetGo()
    {
        if (!_holding) return;
        if (!_lettingGo)
        {
            if (_body.Toss(right =>
                {
                    if (!_holding) return;                               // (taken back meanwhile: an empty swing)
                    EndSteal(false, settle: false);
                    Fling(new Vector2((right ? 1f : -1f) * _rng.RandfRange(FlingSide.Min, FlingSide.Max), -_rng.RandfRange(FlingUp.Min, FlingUp.Max)));
                }))
            {
                _lettingGo = true;
                _stealCap.Start(3);                                      // if something cuts the toss short she just drops it then
                return;
            }
            if (!_body.CanAct && !_body.Listening && _letGoTries++ < 5) { _stealCap.Start(1); return; }
        }
        EndSteal(false);
        if (_body.IdleOnGround) _body.AbortWalk();                       // (she may have stopped in her side view)
        Fling(new Vector2(0f, -200f));                                   // it slips out of her hand
    }

    void Fling(Vector2 velocity)
    {
        EndFling();
        var k = BodySprite.UiFactor;
        _flingV = velocity * k;
        _flingPut = _body.Pointer();
        _flingAt = _flingPut;
        _sensor.SetCursorGrab(true);                                     // a click or Escape: the user has it
        _fling = CreateTween();
        _fling.TweenMethod(Callable.From<float>(_ => FlingStep((float)Math.Clamp(GetProcessDeltaTime(), 0.001, 0.05), k)), 0f, 1f, 3.0);
        _fling.TweenCallback(Callable.From(EndFling));
    }

    void FlingStep(float dt, float k)
    {
        if (_fling == null) return;
        var now = _body.Pointer();
        if (Math.Abs(now.X - _flingPut.X) > 2 || Math.Abs(now.Y - _flingPut.Y) > 2) { EndFling(); return; }      // the user moved the mouse: it is theirs
        _flingV.Y += FlingGravity * k * dt;
        _flingAt += _flingV * dt;
        var area = _body.UsableRect();
        if (_flingAt.X < area.Position.X + 4 && _flingV.X < 0 || _flingAt.X > area.End.X - 5 && _flingV.X > 0) _flingV.X *= -0.5f;
        _flingAt.X = Mathf.Clamp(_flingAt.X, area.Position.X + 4, area.End.X - 5);
        var floor = area.End.Y - 18f * k;                                // (the arrow's own height: it lies on the ground, not in it)
        var rests = false;
        if (_flingAt.Y >= floor && _flingV.Y > 0)
        {
            _flingAt.Y = floor;
            rests = _flingV.Y < 260f * k;
            _flingV = new Vector2(_flingV.X * 0.6f, -_flingV.Y * FlingBounce);
        }
        _flingPut = new Vector2I(Mathf.RoundToInt(_flingAt.X), Mathf.RoundToInt(_flingAt.Y));
        _sensor.MoveCursor(_flingPut.X, _flingPut.Y);
        if (rests) EndFling();
    }

    void EndFling()
    {
        if (_fling == null) return;
        _fling.Kill();
        _fling = null;
        if (!_holding) _sensor.SetCursorGrab(false);
    }

    /// <summary>Lets go of the pointer where it is. <paramref name="takenBack"/>: the user clicked, pressed Escape or picked her up.</summary>
    void EndSteal(bool takenBack, string[]? line = null, string? on = null, bool settle = true)
    {
        if (!_holding) return;
        _holding = false;
        _holdDropIn = 0;
        _holdCoinsSure = false;
        _lettingGo = false;
        _busy = false;
        _stealCap.Stop();
        _stealTween?.Kill();
        _stealTween = null;
        _sensor.SetCursorGrab(false);
        _body.CarryUpdate = null;
        _body.HurryBow = false;
        if (settle && _body.IsChasing) _body.AbortWalk();
        Say(line ?? (takenBack ? _remarks.StealLostSay : _remarks.StealDoneSay), on: on ?? (takenBack ? "steal_lost" : "steal_done"));
        if (!(takenBack && _body.State == BodyController.BodyState.Carried)) Face(on ?? (takenBack ? "steal_lost" : "steal_done"));     // picked up: the grab has its own face
    }

    /// <summary>Debug: poke now (ignores the dice and the wait, not the rules), with the plain arrow.</summary>
    public string DebugPoke() => DebugArrow("plain", false);

    /// <summary>Debug: shoot this kind of arrow now. <paramref name="anyone"/>: whatever the mischief choice (a signed contract is still needed).</summary>
    public string DebugArrow(string kind, bool anyone = true, string? gem = null)
    {
        if (Arrows.Get(kind) == null) return $"she has no '{kind}' arrow";
        _forceKind = kind; _forceAnyone = anyone; _forceGem = gem;
        var r = TryMischief(false);
        if (r.StartsWith("she does not")) EndForce();
        return r;
    }

    /// <summary>Debug: steal now.</summary>
    public string DebugSteal() => TryMischief(true);

    /// <summary>Debug: steal it by a claw line swing that passes it.</summary>
    public string DebugSwingGrab()
    {
        _forceSwing = true;
        var r = TryMischief(true);
        _forceSwing = false;
        return r.StartsWith("she goes") ? "she swings on the claw line and snatches your pointer on the way (if you leave it there)"
            : r.StartsWith("she cannot") ? $"no swing passes your pointer from here: it must be at least {_body.SwingGrabMinTrip:F0} px to the side, not close to the ground, and nothing full screen" : r;
    }

    /// <summary>Debug: a theft by a swing that does not snatch the pointer on the way: she springs at it from the air, or as she lands.</summary>
    public string DebugSwingPounce()
    {
        _forcePounce = true;
        var r = TryMischief(true);
        _forcePounce = false;
        return r.StartsWith("she goes") ? "she swings toward your pointer on the claw line and springs at it straight from there"
            : r.StartsWith("she cannot") ? $"no swing from here: your pointer must be at least {_body.HookSwingMinTrip} px to the side, and nothing full screen" : r;
    }

    /// <summary>Debug: the arrow on a cord, and she runs off with what she reels in.</summary>
    public string DebugReelSteal()
    {
        if (MischiefBlocked(true) is { Length: > 0 } why) return "she does not: " + why;
        var r = DebugArrow("sucker");
        _forceReelSteal = r.StartsWith("she goes");
        return _forceReelSteal ? "she shoots the arrow on a cord, reels your pointer in and runs off with it" : r;
    }
}
