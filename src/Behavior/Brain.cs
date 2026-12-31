using System;
using System.Collections.Generic;
using Godot;
using Lily.Body;
using Lily.Contract;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// What she says and does on her own, always inside what the signed contract allows: nothing happens until it is signed, window
/// titles and game programs are only looked at when those clauses are ticked, and the mischief level decides how much she pesters.
/// Event-driven: window events and one-shot timers only.
/// </summary>
public partial class Brain : Node
{
    readonly IDesktopSensor _sensor;
    readonly BodyController _body;
    readonly SpeechBubble _bubble;
    readonly Func<ContractState?> _contract;
    readonly Remarks _remarks;
    readonly RandomNumberGenerator _rng = new();
    Timer _ignored = null!;
    double _lastRemark = -1e9;

    /// <summary>Quietest she stays between remarks about the screen (seconds).</summary>
    public double RemarkCooldown { get; set; } = 120;
    /// <summary>Chance she says something when a window comes to the front (after the cooldown).</summary>
    public double RemarkChance { get; set; } = 0.5;
    /// <summary>How long she waits, ungrabbed, before she complains (cheeky and gremlin only).</summary>
    public (double Min, double Max) IgnoredSeconds { get; set; } = (300, 600);
    /// <summary>Chance she protests when picked up.</summary>
    public double GrabChance { get; set; } = 0.35;

    // ---- reacting to the scroll while it is being filled in (works before it is signed: it only uses the user's own choices) ----

    static readonly string[] OptionalTicks = { "windows", "games", "typing", "weather" };

    /// <summary>A box was ticked or unticked, or the mischief choice changed.</summary>
    public void ReactToClause(string clauseId)
    {
        var c = _contract();
        if (c == null) return;
        if (clauseId == Lily.Contract.Names.OthersSelect)
        {
            if (Names != null) { Say(Names.SameWord ? _remarks.ContractNameSame : _remarks.ContractOthers, turn: Turn.Now); Face("contract_name"); }
            return;
        }
        if (clauseId == "mischief")
        {
            var pick = c.Choices.GetValueOrDefault("mischief") ?? "";
            if (_remarks.ContractMischief.TryGetValue(pick, out var m)) { Say(m, turn: Turn.Now); if (!Face($"contract_mischief_{pick}")) Face("contract_mischief"); }
            return;
        }
        var on = c.Allows(clauseId);
        if (clauseId == "town_auto")                   // a box under the weather clause: its own words, and it never counts toward "everything on"
        {
            if (c.Allows("weather") && (on ? _remarks.ContractTickOn : _remarks.ContractTickOff).TryGetValue(clauseId, out var autoLines)) Say(autoLines, turn: Turn.Now);
            return;
        }
        if (on && Array.TrueForAll(OptionalTicks, c.Allows) && _remarks.ContractAllOn.Length > 0) { Say(_remarks.ContractAllOn, turn: Turn.Now); Face("contract_all_on"); return; }
        if ((on ? _remarks.ContractTickOn : _remarks.ContractTickOff).TryGetValue(clauseId, out var lines)) { Say(lines, turn: Turn.Now); if (!Face($"contract_{(on ? "on" : "off")}_{clauseId}")) Face(on ? "contract_on" : "contract_off"); }
    }

    /// <summary>What she calls people (set by the app; without it she never remarks on the naming clause).</summary>
    public Names? Names { get; set; }
    string? _lastYou;

    /// <summary>A line on the scroll was finished. Only her word for the user gets a remark, and only when it really changed.</summary>
    public void ReactToField(string fieldId)
    {
        if (fieldId != Lily.Contract.Names.YouField || Names == null) return;
        var you = Names.You;
        var before = _lastYou;
        _lastYou = you;
        if (before == null || string.Equals(before, you, StringComparison.OrdinalIgnoreCase)) return;
        Say(Names.SameWord ? _remarks.ContractNameSame : Names.YouIsDefault ? _remarks.ContractNameDefault : _remarks.ContractName, turn: Turn.Now);
        Face("contract_name");
    }

    /// <summary>The contract was signed.</summary>
    public void ReactToSigned()
    {
        var c = _contract();
        if (c == null) { AfterSigned?.Invoke(); return; }
        if (Array.TrueForAll(OptionalTicks, k => !c.Allows(k))) { Say(_remarks.ContractSignedNone, turn: Turn.Now); Face("signed_none"); }
        else if (Array.TrueForAll(OptionalTicks, c.Allows)) { Say(_remarks.ContractSignedAll, turn: Turn.Now); Face("signed_all"); }
        else { Say(_remarks.ContractSigned, turn: Turn.Now); Face("signed"); }
        WrapUp();
    }

    /// <summary>Called when she has finished her closing words after the signing (the app lets her roam then).</summary>
    public Action? AfterSigned { get; set; }
    /// <summary>Seconds she lets the first reaction sit before the closing words begin.</summary>
    public double WrapUpGap { get; set; } = 1.2;

    /// <summary>A few closing words, one after the other, then she is let loose.</summary>
    async void WrapUp()
    {
        var lines = _remarks.ContractWrapUp;
        var count = Math.Min(lines.Length, 3);
        if (count > 0)
        {
            // her closing words are not interrupted: no remark on a window that comes to the front, no typing or boredom talk, until they are done
            WrappingUp = true;
            try
            {
                // the first reaction was just said; give it time to be read
                await ToSignal(GetTree().CreateTimer(WrapUpGap + SpeechBubble.ReadTime(_bubble.Text)), SceneTreeTimer.SignalName.Timeout);
                for (var i = 0; i < count; i++)
                {
                    if (!IsInsideTree()) return;
                    var line = lines[i];
                    var seconds = SpeechBubble.ReadTime(line);
                    _bubble.Say(line, seconds);
                    await ToSignal(GetTree().CreateTimer(seconds + 0.5), SceneTreeTimer.SignalName.Timeout);
                }
            }
            finally { WrappingUp = false; }
        }
        if (IsInsideTree()) AfterSigned?.Invoke();
    }

    /// <summary>True while she says her closing words after the signing; her other talk waits until they are done.</summary>
    public bool WrappingUp { get; private set; }

    /// <summary>The scroll was closed without signing.</summary>
    public void ReactToClosedEarly() { Say(_remarks.ContractClosedEarly, turn: Turn.Now); Face("closed_early"); }

    // ---- typing rhythm (Clause 5: timing only, never which keys) ----

    /// <summary>A pause longer than this ends a typing streak (seconds).</summary>
    public double TypingGap { get; set; } = 8;
    /// <summary>A streak this long gets a remark, and a break remark when it ends (seconds).</summary>
    public double LongStreakSeconds { get; set; } = 25 * 60;
    /// <summary>Keys per second over a streak of at least <see cref="FastMinSeconds"/> that counts as fast (cheeky and gremlin only).</summary>
    public double FastKeysPerSecond { get; set; } = 6;
    public double FastMinSeconds { get; set; } = 20;
    /// <summary>Hours (local clock, from inclusive, to exclusive) when typing counts as "up late".</summary>
    public (int From, int To) LateHours { get; set; } = (0, 5);
    /// <summary>Quietest she stays after a late-night remark (seconds).</summary>
    public double LateCooldown { get; set; } = 45 * 60;
    /// <summary>Seconds on her clock and the local time; tests replace them so no waiting is needed.</summary>
    public Func<double> Seconds { get; set; } = () => Time.GetTicksMsec() / 1000.0;
    public Func<DateTime> Now { get; set; } = () => DateTime.Now;

    Timer _typingEnd = null!;
    double _streakStart, _lastKey = -1e9, _lastLate = -1e9, _lastFast = -1e9;
    int _streakKeys;
    bool _streakNoted;

    /// <summary>Starts or stops the keyboard watch to match the contract. The watch only runs while Clause 5 is ticked and signed.</summary>
    public void RefreshKeyWatch() => _sensor.SetKeyWatch(Active?.Allows("typing") == true);

    /// <summary>The contract changed (a box, the town, signing, tearing it up): the keyboard watch and the weather question follow it.</summary>
    public void Refresh()
    {
        RefreshKeyWatch();
        RefreshWeather();
        RefreshSteam();
    }

    void OnKey()
    {
        if (Active?.Allows("typing") != true) { _sensor.SetKeyWatch(false); return; }
        var now = Seconds();
        if (now - _lastKey > TypingGap) { _streakStart = now; _streakKeys = 0; _streakNoted = false; }
        _lastKey = now;
        _streakKeys++;
        Bump("poke", 0.0015);                      // typing makes her want to disturb the typist
        Bump("steal", 0.001);
        _typingEnd.Start(TypingGap);              // restarts on every key: it only fires once the typing stops
        var length = now - _streakStart;

        var hour = Now().Hour;
        var late = LateHours.From <= LateHours.To ? hour >= LateHours.From && hour < LateHours.To : hour >= LateHours.From || hour < LateHours.To;
        if (late && _streakKeys >= 20 && now - _lastLate > LateCooldown) { _lastLate = now; Say(_remarks.TypingLateSay, on: "typing_late"); Face("typing_late"); return; }
        if (!_streakNoted && length >= LongStreakSeconds) { _streakNoted = true; Say(_remarks.TypingStreakSay, on: "typing_streak"); Face("typing_streak"); return; }
        if (Pesters && length >= FastMinSeconds && _streakKeys / Math.Max(length, 1) >= FastKeysPerSecond && now - _lastFast > 600)
        {
            _lastFast = now;
            Say(_remarks.TypingFastSay, on: "typing_fast");
            Face("typing_fast");
        }
    }

    void OnTypingEnded()
    {
        if (Active?.Allows("typing") == true && _lastKey - _streakStart >= LongStreakSeconds && _streakNoted) { Say(_remarks.TypingBreakSay, on: "typing_break"); Face("typing_break"); }
    }

    public Brain(IDesktopSensor sensor, BodyController body, SpeechBubble bubble, Func<ContractState?> contract, Remarks remarks)
    {
        _sensor = sensor;
        _body = body;
        _bubble = bubble;
        _contract = contract;
        _remarks = remarks;
        // held, she swings around the pointer: what she says then stays at the pointer, where it can be read
        bubble.Holder = () => body.State == BodyController.BodyState.Carried ? body.Pointer() : null;
        bubble.Head = () => new Vector2I(BodySprite.WindowSize.X / 2, BodySprite.FeetY - BodySprite.Headroom);
        bubble.KeepClear = body.ShownThing;
    }

    public override void _Ready()
    {
        _rng.Randomize();
        _ignored = new Timer { OneShot = true };
        AddChild(_ignored);
        _ignored.Timeout += OnIgnored;
        InitWeather();
        InitMischief();
        InitReferences();
        InitFaces();
        InitGaze();
        InitDig();
        InitProps();
        InitCube();
        InitWield();
        InitSteam();
        InitMood();
        InitBuffs();
        _typingEnd = new Timer { OneShot = true };
        AddChild(_typingEnd);
        _typingEnd.Timeout += OnTypingEnded;
        _sensor.ForegroundChanged += OnForeground;
        _sensor.KeyActivity += OnKey;
        _body.Grabbed += OnGrabbed;
        _body.NapEnded += OnNapEnded;
        _body.NapPlushPick = PickNapPlush;
        _body.Released += OnReleased;
        _body.TumbleBegan += OnTumbleBegan;
        ScheduleIgnored();
        RefreshKeyWatch();
        _lastYou = Names?.You;
    }

    public override void _ExitTree()
    {
        CancelComposing();
        ExitMood();
        ExitMischief();
        ExitReferences();
        ExitFaces();
        ExitGaze();
        ExitDig();
        ExitFood();
        ExitBuffs();
        ExitCooking();
        ExitFishing();
        ExitHunting();
        ExitTarget();
        ExitPlants();
        ExitMeteors();
        ExitWalker();
        ExitCow();
        ExitScenes();
        ExitProps();
        ExitCube();
        ExitWield();
        ExitOutfits();
        ExitStreamer();
        _sensor.SetKeyWatch(false);
        _sensor.KeyActivity -= OnKey;
        _sensor.ForegroundChanged -= OnForeground;
        _body.Grabbed -= OnGrabbed;
        _body.NapEnded -= OnNapEnded;
        _body.Released -= OnReleased;
        _body.TumbleBegan -= OnTumbleBegan;
    }

    // ---- debugging (the debug window drives these; they are never used unless it is open) ----

    /// <summary>Ignore the cooldown and the chance: she remarks every time a window comes to the front.</summary>
    public bool AlwaysRemark { get; set; }
    /// <summary>Behave as if the contract were signed with every clause ticked and mischief at gremlin (nothing is saved).</summary>
    public bool PretendAllowed { get => _pretendAllowed; set { _pretendAllowed = value; Refresh(); } }
    bool _pretendAllowed;
    /// <summary>The last foreign window that came to the front (the debug window itself never counts).</summary>
    public WindowId LastForeign { get; private set; }
    /// <summary>What she decided about the last window, in words.</summary>
    public string LastDecision { get; private set; } = "(no window seen yet)";
    /// <summary>Something she knows or decided changed (the debug window redraws).</summary>
    public event Action? Changed;

    ContractState? _pretend;

    ContractState? Active
    {
        get
        {
            if (PretendAllowed)
            {
                _pretend ??= new ContractState();
                _pretend.Signed = true;
                foreach (var k in new[] { "windows", "games", "typing", "weather", "grownup" }) _pretend.Ticks[k] = true;
                _pretend.Choices["mischief"] = "gremlin";
                return Veiled(_pretend);
            }
            return _contract() is { Signed: true } s ? Veiled(s) : null;      // (streamer mode hides some clauses from her)
        }
    }

    string Mischief => Active?.Choices.GetValueOrDefault("mischief") ?? "angelic";

    bool Pesters => Mischief is "cheeky" or "gremlin";

    /// <summary>The contract as she sees it, for the debug window.</summary>
    public string ContractSummary()
    {
        var c = Active;
        if (c == null) return "contract not signed: she does nothing by herself";
        return UrgeSummary() + "\n" + $"windows:{(c.Allows("windows") ? "on" : "off")}, games: {(c.Allows("games") ? "on" : "off")}, typing: {(c.Allows("typing") ? "on" : "off")}, mischief: {Mischief}";
    }

    /// <summary>What a line does when another is still being read.</summary>
    enum Turn
    {
        /// <summary>Waits for it, and for the end of whatever she is performing (dropped when it gets stale).</summary>
        Wait,
        /// <summary>Is not said at all: a cry or a reaction that would make no sense later.</summary>
        Skip,
        /// <summary>Takes its place: an answer to what the user just clicked.</summary>
        Now,
    }

    /// <summary>She is in the middle of something with lines of its own (a dig, a go at fishing ...): remarks about other things wait.</summary>
    bool Performing => _unwrapping || _body.Digging || _body.Wielding || _body.Propping || _body.Holing || _body.Diving || _body.Cooking
        || _body.Fishing || _body.Planting || _body.Eating || _body.AtTarget || _body.InScene;

    /// <summary>A line that belongs to what she is doing, but must not cut off the one before it: said once that has been read.</summary>
    void SayAfter(string line, double patience = 8, int lift = 0)
    {
        if (line.Length > 0) _bubble.SayWhenFree(line, null, lift, patience, () => !WrappingUp && !_body.Asleep && !_body.Listening && !_body.Napping);
    }

    /// <summary>Says one of the lines. <paramref name="on"/> names the moment: now and then a reference for it takes the line's place.</summary>
    /// <returns>Whether she spoke or will as soon as the line on show has been read (not while closing words are being said, asleep, napping or in a conversation).</returns>
    bool Say(IReadOnlyList<string> lines, string? title = null, string? temp = null, double? seconds = null, string? on = null, Turn turn = Turn.Wait)
    {
        if (turn == Turn.Skip && _bubble.Showing) return false;
        if (WrappingUp) return false;                                            // her closing words after the signing are not cut into
        if (_body.Asleep || _body.Listening || _body.Napping) return false;      // while the note is open the conversation has her attention; asleep she says nothing
        if (on != null && Reference(on, ReferenceChance) is { } reference) lines = reference.Say;
        if (lines.Count == 0) return false;
        var line = lines[_rng.RandiRange(0, lines.Count - 1)];
        if (title != null) line = line.Replace("{title}", title);
        if (temp != null) line = line.Replace("{temp}", temp);
        if (turn != Turn.Wait) _bubble.Say(line, seconds);
        else _bubble.SayWhenFree(line, seconds, ready: () => !WrappingUp && !_body.Asleep && !_body.Listening && !_body.Napping && !Performing && _pending == null);
        return true;
    }

    // ---- looking at the screen (only when ticked) ----

    void OnForeground(WindowId id)
    {
        LastForeign = id;
        _frontInfo = null;
        RefreshDigMood(id);
        MoodForeground(id);
        Bump("poke", 0.02);                         // a new window stirs her up a little
        if (WrappingUp) { Decide("she is saying her closing words after the signing"); return; }
        var c = Active;
        if (c == null) { Decide("contract not signed"); return; }
        if (!c.Allows("windows") && !c.Allows("games")) { Decide("neither Clause 3 (windows) nor Clause 4 (games) is ticked"); return; }
        if (!_sensor.IsProgramWindow(id)) { Decide("not a program's window (the desktop, the taskbar, a system pop-up): nothing to look at"); return; }
        CancelComposing();                          // what she was about to say was about the window before
        var now = Time.GetTicksMsec() / 1000.0;
        var info = _sensor.GetInfo(id);
        if (c.Allows("windows")) _frontInfo = info;
        var what = $"\"{info.Title}\" / {info.Program}";
        if (!AlwaysRemark)
        {
            if (now - _lastRemark < RemarkCooldown) { Decide($"{what}: quiet for another {RemarkCooldown - (now - _lastRemark):0} s"); return; }
            var chance = RemarkChance * MoodLean("talk");      // watching something she likes, she says less
            if (_rng.Randf() > chance) { Decide($"{what}: not in the mood (chance {chance:P0})"); return; }
        }
        Remark(id, c, now, info);
    }

    void Remark(WindowId id, ContractState c, double now, WindowInfo info, bool model = true)
    {
        var what = $"\"{info.Title}\" / {info.Program}";
        if (_remarks.IsIgnored(info)) { Decide($"{what}: on the list of windows she leaves alone (remarks.json, ignore_windows)"); return; }
        // a window she has a reference for (titles are read under Clause 3; under Clause 4 alone only the entries about games count)
        if (SayWindowReference(info, gamesOnly: !c.Allows("windows")))
        {
            _lastRemark = now;
            Decide($"{what}: a reference ({LastReference!.Franchise}{(LastReference.Theme.Length > 0 ? ", theme " + LastReference.Theme : "")})");
            Face("window");
            return;
        }
        if (c.Allows("games") && _remarks.IsGame(info.Program)) { _lastRemark = now; Decide($"{what}: a game"); Say(_remarks.GameSay, on: "game"); Face("game"); return; }
        if (!c.Allows("windows")) { Decide($"{what}: not a known game, and Clause 3 is off"); return; }
        WindowRemark(id, info, now, model);
    }

    void Decide(string text)
    {
        LastDecision = text;
        Changed?.Invoke();
    }

    /// <summary>Debug: remark on the last window now, whatever the cooldown and chance say.</summary>
    public void RemarkNow(bool model = true)
    {
        var c = Active;
        if (c == null) { Decide("contract not signed (tick 'pretend' in the debug window)"); return; }
        if (LastForeign.IsNone) { Decide("no window seen yet: click another program first"); return; }
        if (!_sensor.IsProgramWindow(LastForeign)) { Decide("the last window in front was not a program's window (the desktop, the taskbar, a system pop-up)"); return; }
        Remark(LastForeign, c, Time.GetTicksMsec() / 1000.0, _sensor.GetInfo(LastForeign), model);
    }

    /// <summary>Debug: say a line from one of the groups.</summary>
    public void SayNow(string group)
    {
        var lines = group switch
        {
            "game" => _remarks.GameSay,
            "ignored" => _remarks.IgnoredSay,
            "gremlin" => _remarks.GremlinIgnoredSay,
            "grabbed" => _remarks.GrabbedSay,
            "released" => _remarks.ReleasedSay,
            "nap_woken" => NapLines(Mischief == "angelic" ? "woken_angelic" : "woken"),
            "nap_wake" => NapLines("wake"),
            "nap_coins" => NapLines("coins"),
            "tumble" => _remarks.TumbleSay,
            "spun" or "spun_hard" or "upside_down" or "shaken" or "release_dizzy" => _remarks.HandledSay.GetValueOrDefault(group) ?? Array.Empty<string>(),
            "suck" => _remarks.SuckSay,
            "pop" => _remarks.PopSay,
            "typing" => _remarks.TypingStreakSay,
            "late" => _remarks.TypingLateSay,
            "fast" => _remarks.TypingFastSay,
            "break" => _remarks.TypingBreakSay,
            "names" => new[] { "{You}! yes, you. and out there: one {other}, many {others}. {Others} everywhere." },
            "name" => _remarks.ContractName,
            "others" => _remarks.ContractOthers,
            _ => _remarks.GenericWindow,
        };
        Say(lines, "Example", turn: Turn.Now);
    }

    public void HideBubble() => _bubble.Fade();

    // ---- being ignored, picked up, put down ----

    void ScheduleIgnored() => _ignored.Start(_rng.RandfRange((float)IgnoredSeconds.Min, (float)IgnoredSeconds.Max));

    void OnIgnored()
    {
        Bump("steal", 0.2);                         // being ignored makes the gremlin restless
        Bump("poke", 0.1);
        if (_body.Listening || _body.Napping) { ScheduleIgnored(); return; }      // being talked to is not being ignored; asleep she does not mind
        if (_body.State != BodyController.BodyState.Carried && !_busy && !_body.Tumbling) Face("ignored");     // the face needs no contract: even the angelic one gets bored
        if (Pesters && _body.State != BodyController.BodyState.Carried)
            Say(Mischief == "gremlin" && _rng.Randf() < 0.5 ? _remarks.GremlinIgnoredSay : _remarks.IgnoredSay, on: "ignored");
        ScheduleIgnored();
    }

    void OnGrabbed()
    {
        EndFling();
        EndSteal(true);
        CancelShot();
        HoldUp();                                // on her way out or home: it waits till she is put down
        _busy = false;
        ScheduleIgnored();                       // being held is not being ignored
        var asleep = GrabbedAsleep();            // picked up in her sleep: the woken face and line, not the usual protest
        if (!asleep) Face("grabbed");
        GetTree().CreateTimer((asleep ? 1.6 : GrabFaceSeconds) * (Pace > 0 ? Pace : 1)).Timeout += () => { if (_body.State == BodyController.BodyState.Carried) Face("carried"); };
        if (asleep || GroanedAt()) return;
        if (!Pesters || _rng.Randf() >= GrabChance) return;
        // she leaps up to the pointer first: a bubble shown at once would flash at the spot she just left
        GetTree().CreateTimer(GrabSayDelay * (Pace > 0 ? Pace : 1)).Timeout += () => { if (_body.State == Lily.Body.BodyController.BodyState.Carried) Say(_remarks.GrabbedSay, on: "grabbed", turn: Turn.Skip); };
    }

    /// <summary>Seconds after being picked up before she protests (the leap to the pointer takes 0.14 s).</summary>
    public double GrabSayDelay { get; set; } = 0.25;
    public double Pace { get; set; } = 1;

    /// <summary>A cry while she is thrown, sucked into the crystal or shot out of it (cheeky and gremlin only; angelic stays silent). Short, so it ends with the flight.</summary>
    void OnTumbleBegan(string kind)
    {
        _tumbleKind = kind;
        Face(kind is "suck" or "pop" ? kind : "thrown");
        if (kind == "spit") { Say(PlantData.Lines.GetValueOrDefault("cow_out") ?? System.Array.Empty<string>(), seconds: 1.6, on: "plant_cow_out", turn: Turn.Now); return; }
        if (!Pesters) return;
        Say(kind switch { "suck" => _remarks.SuckSay, "pop" => _remarks.PopSay, _ => _remarks.TumbleSay }, seconds: 1.6, on: kind == "thrown" ? "tumble" : kind, turn: Turn.Skip);
    }

    void OnReleased()
    {
        GazeAfterTouch();                            // (what she was saying stays up until it has been read)
        if (_body.Dizziness >= _body.DizzyAt * 0.7f) { DizzyOnRelease(); return; }
        if (!_body.Tumbling) Face("released");       // (a throw has its own face already)
        if (Pesters && _rng.Randf() < GrabChance * 0.6) Say(_remarks.ReleasedSay, on: "released", turn: Turn.Skip);
    }

    /// <summary>The idle timer ran out (the self-test calls this instead of waiting minutes).</summary>
    public void TriggerIgnoredForTest() => OnIgnored();
}
