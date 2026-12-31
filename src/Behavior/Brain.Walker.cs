using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Body;

namespace Lily.Behavior;

/// <summary>The walking machine's visit: how often, what it gives, the race, all words (assets/data/walker.json, which explains the numbers).</summary>
public sealed class WalkerData
{
    public const string Path = "res://assets/data/walker.json";

    public (double Min, double Max) EveryDays = (6, 12);
    public double FirstDays = 3, Retry = 120, Present = 300, Patience = 90, Luck = 2, Dance = 6;
    public (int Least, int Most) Pays = (400, 800);
    public int Least = 2;
    public float RaceSpeed = 3.4f, WinAt = 0.82f, LoseAt = 1.12f;
    public (int Least, int Most) RaceFar = (260, 1100);
    public Dictionary<string, float> Wins { get; } = new();
    public Dictionary<string, string[]> Lines { get; } = new();
    public Dictionary<string, string[]> Latch { get; } = new();

    public static WalkerData Load(string path = Path)
    {
        var data = new WalkerData();
        var parsed = Json.ParseString(FileAccess.GetFileAsString(path));
        if (parsed.VariantType != Variant.Type.Dictionary) { GD.PushError($"Lily: cannot read {path}"); return data; }
        var d = parsed.AsGodotDictionary();
        var every = d["every_days"].AsGodotArray();
        data.EveryDays = (every[0].AsDouble(), every[1].AsDouble());
        (data.FirstDays, data.Retry, data.Present, data.Patience) = (d["first_days"].AsDouble(), d["retry_seconds"].AsDouble(), d["present_seconds"].AsDouble(), d["patience_seconds"].AsDouble());
        (data.Luck, data.Least, data.Dance) = (d["luck"].AsDouble(), d["least"].AsInt32(), d["dance_seconds"].AsDouble());
        var pays = d["pays"].AsGodotArray();
        data.Pays = (pays[0].AsInt32(), pays[1].AsInt32());
        var race = d["race"].AsGodotDictionary();
        (data.RaceSpeed, data.WinAt, data.LoseAt, data.RaceFar) = (race["speed"].AsSingle(), race["win_at"].AsSingle(), race["lose_at"].AsSingle(), (race["least"].AsInt32(), race["most"].AsInt32()));
        foreach (var (who, chance) in race["wins"].AsGodotDictionary()) data.Wins[who.AsString()] = chance.AsSingle();
        foreach (var (into, key) in new[] { (data.Lines, "say"), (data.Latch, "latch") })
            foreach (var (moment, lines) in d[key].AsGodotDictionary()) into[moment.AsString()] = lines.AsGodotArray().Select(x => x.AsString()).ToArray();
        return data;
    }
}

/// <summary>
/// The walking machine comes to visit (rare; Design/walker-visit.md, first slice): it rolls in, is shy, takes something of her over by the hand
/// (the sync), races her, gives her what it has dug up, dances and rolls off. The visit is written as one story (<see cref="RunWalker"/>) whose
/// steps wait for the machine (<see cref="It"/>) and for her (<see cref="She"/>). Not a scene: picked up or called away, she finds it waiting and
/// the step starts over. What it gives is settled when it comes (Owed). Hidden, or something full-screen in front: it is hers at once.
/// </summary>
public partial class Brain
{
    const string WalkerScene = "walker";

    WalkerWindow? _walker;
    SpeechBubble? _walkerBubble;
    Timer? _walkerDue;
    string _walkerSettings = "";
    bool _walkersOn = true, _walkerWanted, _walkerHurry, _walkerSynced, _walkerRaced, _walkerFound;
    double _walkerNext;                          // when it comes again (seconds since 1970)
    int _walkerRun, _walkerPokes, _walkerSide;   // _walkerSide: which edge it came over (-1 left, 1 right)
    double _walkerPokedAt;
    readonly List<TaskCompletionSource<bool>> _walkerWaits = new();

    public WalkerData WalkerData { get; set; } = WalkerData.Load();
    /// <summary>"" (none), "arrive", "sync", "race", "gift", "bye", "wait" (she was called away), "leave".</summary>
    public string WalkerPhase { get; private set; } = "";
    public bool WalkerHere => WalkerPhase.Length > 0;
    public bool WalkersOn => _walkersOn;
    /// <summary>How the race ended: "won" (she was first), "lost", "" = none yet.</summary>
    public string LastRace { get; private set; } = "";
    public string LastLatchLine { get; private set; } = "";
    /// <summary>Forced by a test: does the machine win the race?</summary>
    public bool? WalkerWins { get; set; }
    /// <summary>The time (seconds since 1970; a test sets it).</summary>
    public Func<double> WalkerClock { get; set; } = () => Time.GetUnixTimeFromSystem();
    public double WalkerNext => _walkerNext;

    /// <summary>Lets the machine visit (after <see cref="StartScenes"/>).</summary>
    public void UseWalker(WalkerWindow walker, SpeechBubble bubble, string settingsFile)
    {
        (_walker, _walkerBubble, _walkerSettings) = (walker, bubble, settingsFile);
        bubble.Holder = () => walker.Head;
        bubble.HolderGap = 4;
        if (settingsFile.Length > 0)
        {
            var saved = new ConfigFile();
            saved.Load(settingsFile);
            _walkersOn = (bool)saved.GetValue("walker", "on", true);
            _walkerNext = (double)saved.GetValue("walker", "next", 0.0);
        }
        if (_walkerNext <= 0) PlanWalker(WalkerData.FirstDays);
        walker.Clicked += OnWalkerClicked;
        AddChild(_walkerDue = new Timer { OneShot = true });
        _walkerDue.Timeout += SetWalkerClock;
        _body.WalkerOnWander = OnWalkerPause;
        _sensor.ForegroundChanged += OnWalkerForeground;
        SetWalkerClock();
    }

    void ExitWalker()
    {
        if (_walker == null) return;
        _sensor.ForegroundChanged -= OnWalkerForeground;
        _body.WalkerOnWander = null;
        _walkerRun++;
        _walker = null;
        ReleaseWalkerWaits();
    }

    /// <summary>The settings sheet's tick.</summary>
    public void SetWalkersOn(bool on)
    {
        _walkersOn = on;
        SaveWalker();
        if (!on) CutWalker();
        SetWalkerClock();
    }

    void SaveWalker()
    {
        if (_walkerSettings.Length == 0) return;
        var saved = new ConfigFile();
        saved.Load(_walkerSettings);
        saved.SetValue("walker", "on", _walkersOn);
        saved.SetValue("walker", "next", _walkerNext);
        saved.Save(_walkerSettings);
    }

    void PlanWalker(double days)
    {
        _walkerNext = WalkerClock() + days * 86400;
        _walkerWanted = false;
        SaveWalker();
    }

    /// <summary>Is it due? Asked once an hour at most (days are too long for one timer), and every few minutes once it is.</summary>
    void SetWalkerClock()
    {
        if (_walkerDue == null) return;
        _walkerDue.Stop();
        _walkerWanted = false;
        if (!_walkersOn) return;
        var left = _walkerNext - WalkerClock();
        if (left <= 0) { _walkerWanted = true; _walker?.Prepare(); }
        _walkerDue.Start(left <= 0 ? WalkerData.Retry : Math.Min(left + 1, 3600));
    }

    /// <summary>Why it cannot come just now; "" = it can.</summary>
    string WalkerWaits => _walker is not { Loaded: true } ? "no walking machine in this mode"
        : WalkerHere ? "it is here already"
        : PlantStage >= 0 ? "something is in the ground on the taskbar"
        : MeteorHere ? "a meteor has come down"
        : Trip != Expedition.Home ? "she is not home"
        : ShopHere ? "the shop is here"
        : _busy || _body.StayingNear || !_body.IdleOnGround || _body.Planting ? "she is not free (on the ground, doing nothing else)"
        : WalkerHidden ? "she is hidden, or something full-screen is in front" : "";

    bool WalkerHidden => _body.Asleep || _sensor.IsFullscreen(_sensor.GetForeground());

    bool OnWalkerPause()
    {
        if (WalkerHere) return false;                                    // (it asks for her itself)
        if (!_walkerWanted || !_walkersOn || _busy || (IdleFor?.Invoke() ?? 0) >= WalkerData.Present || WalkerWaits.Length > 0) return false;
        return WalkerComes();
    }

    float WalkerArt(string number) => _walker!.Number(number) * BodySprite.ArtScale;

    /// <summary>
    /// Which edge it comes over: the side beside her must have room for it. Rather one with no monitor behind it, and rather where it does
    /// not stand in the middle of the window in front. 0 = no room.
    /// </summary>
    int WalkerEdge()
    {
        var screen = _body.UsableRect();
        var need = WalkerArt("gift_apart") + 95 * BodySprite.ArtScale;
        var best = (Side: 0, Worth: -1f);
        foreach (var side in new[] { -1, 1 })
        {
            if ((side < 0 ? _body.CentreX - screen.Position.X : screen.End.X - _body.CentreX) < need) continue;
            var x = _body.CentreX + side * WalkerArt("gift_apart");
            var edge = new Vector2I(side < 0 ? screen.Position.X - 20 : screen.End.X + 20, screen.End.Y - 40);
            var worth = (_body.Screens().Any(s => s.HasPoint(edge)) ? 0 : 1) + (_body.KeepClearSpan() is { } span && x > span.From && x < span.To ? 0 : 2) + 0.5f * _rng.Randf();
            if (worth > best.Worth) best = (side, worth);
        }
        return best.Side;
    }

    bool WalkerComes()
    {
        var side = WalkerEdge();
        if (side == 0 || !_body.BeginVisit(OnWalkerLost)) return false;
        HandOverLate(WalkerScene);                                       // (left over from before a restart)
        var find = Finds.Toward(Finds.Pick(_rng.Randf, rarity: RollWalkerRarity(), luck: WalkerData.Luck), Collection, _rng.Randf);
        Owed.Promise(WalkerScene, new Owed.Prize(Roll(WalkerData.Pays), find == null ? Array.Empty<string>() : new[] { find.Id }));
        PlanWalker(_rng.RandfRange((float)WalkerData.EveryDays.Min, (float)WalkerData.EveryDays.Max));      // (saved at once: a restart does not bring it again)
        SetWalkerClock();
        (_walkerHurry, _walkerSynced, _walkerRaced, _walkerFound, _walkerPokes, _walkerSide, LastRace) = (false, false, false, false, 0, side, "");
        WalkerPhase = "arrive";
        _walker!.Speed = Math.Max(0.1f, _body.PlantSpeed);
        Changed?.Invoke();
        RunWalker(++_walkerRun);
        return true;
    }

    int RollWalkerRarity()
    {
        for (var i = 0; i < 60; i++) if (Finds.RollRarity(_rng.Randf, WalkerData.Luck) is var r && r >= WalkerData.Least) return r;
        return WalkerData.Least;
    }

    // ---- waiting for each other ------------------------------------------------------------------

    /// <summary>Starts something and waits until it says it is done. False = it was cut short.</summary>
    Task<bool> Until(Action<Action> start)
    {
        var wait = new TaskCompletionSource<bool>();
        _walkerWaits.Add(wait);
        start(() => { if (_walkerWaits.Remove(wait)) wait.TrySetResult(true); });
        return wait.Task;
    }

    Task<bool> It(Action<WalkerWindow, Action> what) => _walker is { InUse: true } it ? Until(done => what(it, done)) : Task.FromResult(false);
    Task<bool> She(Action<BodyController, Action> what) => _body.Visiting ? Until(done => what(_body, done)) : Task.FromResult(false);
    Task<bool> Pause(double seconds) => Until(done => GetTree().CreateTimer(seconds / Math.Max(0.1f, _body.PlantSpeed)).Timeout += done);

    static async Task<bool> Both(Task<bool> a, Task<bool> b) => await a & await b;

    void ReleaseWalkerWaits()
    {
        var waits = _walkerWaits.ToList();
        _walkerWaits.Clear();
        foreach (var w in waits) w.TrySetResult(false);
    }

    /// <summary>She was picked up or called away.</summary>
    void OnWalkerLost()
    {
        _walker?.Drop();
        ReleaseWalkerWaits();
    }

    // ---- the visit -------------------------------------------------------------------------------

    async void RunWalker(int run)
    {
        bool Over() => run != _walkerRun || _walker == null || !IsInstanceValid(this);
        foreach (var (phase, step) in new (string, Func<Task<bool>>)[] { ("arrive", WalkerArrives), ("sync", WalkerSyncs), ("race", WalkerRaces), ("gift", WalkerGives), ("bye", WalkerLeaves) })
        {
            while (true)
            {
                if (_walkerHurry && phase is ("arrive" or "sync" or "race")) break;
                WalkerPhase = phase;
                Changed?.Invoke();
                var done = await step();
                if (Over()) return;
                if (done) break;
                if (_walkerHurry && _body.Visiting) continue;                    // (told to say goodbye in the middle of it)
                WalkerPhase = "wait";
                var back = await WaitForHer(run);
                if (Over()) return;
                if (!back) { await LeaveWithoutHer(); if (!Over()) EndWalker(); return; }
            }
        }
        EndWalker();
        if (await Pause(5) && !Over() && !WalkerHere) SayWalker("after");
    }

    /// <summary>It stands and looks for her; as soon as she is free again on this screen they go on. False = it has waited long enough.</summary>
    async Task<bool> WaitForHer(int run)
    {
        const double step = 0.4;
        var said = false;
        _walker!.Drop();
        for (var waited = 0.0; waited < WalkerData.Patience; waited += step)
        {
            if (!_walker.Moving && waited > 0.7 && _walker.Playing is not ("calm" or "puzzled" or "turn")) _walker.FaceFront(() => _walker?.Play("puzzled", () => _walker?.Rest()));
            if (!said && waited > 2) { said = true; Latch("wait"); }
            if (!await Pause(step) || run != _walkerRun || _walker == null) return false;
            if (_body.State == BodyController.BodyState.Perched && _body.CanAct && !_busy) { _body.DropDown(_ => { }); continue; }
            if (_busy || !_body.IdleOnGround || _body.Planting) continue;
            var here = _body.UsableRect();
            if (_walker.X < here.Position.X || _walker.X >= here.End.X)
            {
                foreach (var screen in _body.Screens()) if (_walker.X >= screen.Position.X && _walker.X < screen.End.X) { _body.CrossToScreen(screen, 1.6f, () => { }); break; }
                continue;
            }
            if (!_body.BeginVisit(OnWalkerLost)) continue;
            SayWalker("back");
            return true;
        }
        return false;
    }

    /// <summary>So and so far apart (art px), facing each other; it stays where it is, she goes to the side she is on if there is room.</summary>
    async Task<bool> Together(string apart, bool side)
    {
        var screen = _body.UsableRect();
        var (far, half) = (WalkerArt(apart), BodySprite.WindowSize.X / 2f);
        var way = _body.CentreX >= _walker!.X ? 1 : -1;
        bool Fits(int w) => _walker.X + w * far - half >= screen.Position.X && _walker.X + w * far + half <= screen.End.X;
        if (!Fits(way) && Fits(-way)) way = -way;
        var x = _walker.X + way * far;
        var toward = way < 0;                                            // she looks to the right when she stands on its left
        var turned = _walker.Front && !side ? Task.FromResult(true) : It((it, done) => it.FaceSide(way > 0, done));
        if (Math.Abs(x - _body.CentreX) > 5)
        {
            var arrivesTurned = side && x > _body.CentreX == toward;
            if (!await She((she, done) => she.VisitWalk(x, 1.1f, arrivesTurned, done))) return false;
        }
        if (!await turned) return false;
        return await (side ? She((she, done) => she.VisitSide(toward, done)) : She((she, done) => she.VisitFront(done)));
    }

    async Task<bool> WalkerArrives()
    {
        var it = _walker!;
        if (!it.InUse)
        {
            SayWalker("hear");
            Face("walker_hear");
            if (!await Pause(1.6)) return false;
            var screen = _body.UsableRect();
            // (she may have been moved a little: it comes to stand where she is now)
            var stop = Math.Clamp(_body.CentreX + _walkerSide * WalkerArt("gift_apart"), screen.Position.X + 90 * BodySprite.ArtScale, screen.End.X - 90 * BodySprite.ArtScale);
            it.Begin(screen, _walkerSide < 0 ? screen.Position.X - 110 * BodySprite.ArtScale : screen.End.X + 110 * BodySprite.ArtScale, _walkerSide < 0);
            RaiseWalker();
            Face("walker_see");
            if (!await It((w, done) => w.RollTo(stop, done, true))) return false;
        }
        else if (it.Moving) return await Pause(0.5) && await WalkerArrives();
        if (!await Pause(0.7) || !await It((w, done) => w.FaceFront(done))) return false;
        if (!await It((w, done) => w.Play("startled", done))) return false;
        Latch("meet");
        if (!await It((w, done) => w.Play("hide", done))) return false;
        it.Rest();
        Face("walker_meet");
        SayWalker("meet");
        if (!await Pause(1.4) || !await It((w, done) => w.Play("wave", done))) return false;
        it.Rest();
        return await Heard();
    }

    /// <summary>Until what is being said has been read.</summary>
    async Task<bool> Heard()
    {
        for (var i = 0; i < 60 && (_bubble.Showing || _walkerBubble!.Showing || _bubble.HasWaiting); i++) if (!await Pause(0.25)) return false;
        return true;
    }

    async Task<bool> WalkerSyncs()
    {
        if (_walkerSynced) return true;
        var it = _walker!;
        SayWalker("sync");
        if (!await Together("sync_apart", true)) return false;
        if (!await It((w, done) => w.Play("offer", done))) return false;
        it.Play("hold");
        // half way, back a little, then all the way
        Vector2 meet = it.Point("meet");
        if (!await Pause(0.4) || !await She((she, done) => she.VisitReach(meet, 0.62f, 0.4, done)) || !await Pause(0.3)
            || !await She((she, done) => she.VisitReach(meet, 0.42f, 0.2, done)) || !await Pause(0.25) || !await She((she, done) => she.VisitReach(meet, 1f, 0.45, done))) return false;
        if (!await It((w, done) => w.Play("touch", done))) return false;
        Face("walker_sync");
        var frame = it.Clips["sync"].Frame;
        var pulses = It((w, done) => w.Play("sync", done));
        if (!await Pause(it.Number("ring") * frame)) return false;
        it.Ring(meet);
        if (!await Pause((it.Clips["sync"].Count - 10 - it.Number("ring")) * frame)) return false;      // (the last ten frames: they let go)
        if (!await Both(pulses, She((she, done) => she.VisitHandDown(0.5, done)))) return false;
        _walkerSynced = true;
        // she waves, and it does the same a beat late
        if (!await Both(It((w, done) => w.Play("copy", done)), She((she, done) => she.VisitWave(1.5, done)))) return false;
        it.Rest();
        Latch("first");
        if (!await Heard()) return false;
        Face("walker_meet");
        SayWalker("answer");
        return await She((she, done) => she.VisitFront(done)) && await Heard();
    }

    async Task<bool> WalkerRaces()
    {
        if (_walkerRaced) return true;
        var it = _walker!;
        var screen = _body.UsableRect();
        var art = BodySprite.ArtScale;
        // to the far end: where there is more room; whoever is behind ends up beside the other
        var way = _body.CentreX < screen.Position.X + screen.Size.X / 2f ? 1 : -1;
        var wins = WalkerWins ?? _rng.Randf() < WalkerData.Wins.GetValueOrDefault(Mischief, 0.4f);
        var apart = WalkerArt("gift_apart");
        var edge = way > 0 ? screen.End.X : screen.Position.X;
        var hers = edge - way * (wins ? apart + 100 * art : BodySprite.WindowSize.X / 2f + 10 * art);
        if (Math.Abs(hers - _body.CentreX) > WalkerData.RaceFar.Most) hers = _body.CentreX + way * WalkerData.RaceFar.Most;
        var its = hers + (wins ? way : -way) * apart;
        if ((hers - _body.CentreX) * way < WalkerData.RaceFar.Least || (its - it.X) * way < it.RollLeast) { _walkerRaced = true; return true; }      // no room: no race
        _walkerRaced = true;                                             // (called away in the middle of it, there is no second one)
        SayWalker("race");
        Face("walker_race");
        if (!await Heard()) return false;
        Latch("race");
        if (!await It((w, done) => w.FaceSide(way > 0, done)) || !await Heard()) return false;
        // it leaves so late that it gets there a little before her, or a little after; as a gremlin it does not wait for anything
        var from = _body.CentreX;
        var time = _body.VisitSeconds(Math.Abs(hers - from), WalkerData.RaceSpeed);
        var late = Math.Max(0, time * (wins ? WalkerData.WinAt : WalkerData.LoseAt) - it.RollSeconds(Math.Abs(its - it.X)) / it.Speed);
        if (wins && Mischief == "gremlin") late *= 0.2;
        var first = "";
        async Task<bool> Run()
        {
            if (!await She((she, done) => she.VisitWalk(hers, WalkerData.RaceSpeed, false, done))) return false;
            if (first.Length == 0) first = "won";
            return true;
        }
        async Task<bool> Roll()
        {
            if (!await Pause(late * _body.PlantSpeed) || !await It((w, done) => w.RollTo(its, done))) return false;
            if (first.Length == 0) first = "lost";
            return true;
        }
        if (!await Both(Run(), Roll())) return false;
        LastRace = first;
        if (!await It((w, done) => w.FaceSide(_body.CentreX > w.X, done))) return false;
        Face(first == "won" ? "walker_won" : "walker_lost");
        SayWalker(first);
        if (first == "won") _body.VisitHop(9);
        if (!await It((w, done) => w.FaceFront(done))) return false;
        if (!await It((w, done) => w.Play(first == "won" ? "puzzled" : "giggle", done))) return false;
        it.Rest();
        if (!await Heard()) return false;
        Latch(first == "won" ? "lost" : "won");
        return await Heard();
    }

    async Task<bool> WalkerGives()
    {
        var it = _walker!;
        if (Owed.For(WalkerScene) is not { } prize) return true;
        var find = prize.Finds.Select(id => Finds.ById(id)).FirstOrDefault(f => f != null && BodySprite.FindPicture(f.Id) != null);
        if (!await Together("gift_apart", false)) return false;
        // turned as it is when it faces her: then its tail is where the turn to her begins
        if (it.Right != _body.CentreX > it.X && !await It((w, done) => w.FaceSide(_body.CentreX > w.X, done))) return false;
        if (!await It((w, done) => w.FaceFront(done))) return false;
        if (find != null)
        {
            var picture = BodySprite.FindPicture(find.Id)!;
            Latch("rummage");
            it.Item = picture;
            if (!await It((w, done) => w.Play("rummage", done))) return false;
            Latch("show", $"{find.A} {find.Name}".Trim());
            Face("walker_show");
            if (!await It((w, done) => w.Play("show", done))) return false;
            SayWalker("take");
            it.TurnedToHer();
            if (!await It((w, done) => w.Play("give", done))) return false;
            it.Play("spit");
            if (!await She((_, done) => it.Toss(_body.Reach(picture), done))) return false;
            var tier = Finds.RarityOf(find);
            _body.Caught(picture, tier.Colour, tier.Excitement, () =>
            {
                TakeWalkerFind(find.Id);
                var line = Finds.Line(find, Collection.Count(find.Id), _rng.Randf);
                Face($"dig_{tier.Id}");
                if (line.Length == 0 || _body.Asleep) return 2.2;
                var seconds = SpeechBubble.ReadTime(line) + 0.3;
                _bubble.Say(line, seconds, _body.FindLift);
                return seconds;
            });
            while (_body.Visiting && _body.Catching.Length > 0) if (!await Pause(0.2)) return false;
        }
        else if (!await It((w, done) => w.FaceSide(_body.CentreX > w.X, done))) return false;
        // and the change
        Latch("spit");
        it.Play("spit", it.Rest);
        for (var n = 0; n < it.CoinFrames.Length; n++)
        {
            if (!await Pause((it.CoinFrames[n] - (n == 0 ? 0 : it.CoinFrames[n - 1])) * it.Clips["spit"].Frame)) return false;
            if (Owed.For(WalkerScene) is not { } left) break;
            var share = left.Copper / (it.CoinFrames.Length - n);
            Owed.Promise(WalkerScene, left with { Copper = left.Copper - share });       // (saved before it is paid: never twice)
            Pay(share, "walker", it.Point("snout"));
        }
        HandOver(WalkerScene);                                           // (whatever had no picture)
        if (!await Pause(1.2)) return true;                              // (all of it is hers by now)
        SayWalker("thanks");
        return await Heard() || true;
    }

    void TakeWalkerFind(string id)
    {
        if (Owed.For(WalkerScene) is not { } prize || !prize.Finds.Contains(id)) return;
        Owed.Promise(WalkerScene, prize with { Finds = prize.Finds.Where(f => f != id).ToArray() });
        Collection.Add(id);
        _walkerFound = true;
    }

    async Task<bool> WalkerLeaves()
    {
        var it = _walker!;
        if (!await It((w, done) => w.FaceFront(done))) return false;
        Latch("bye");
        if (!await Pause(1.5)) return false;
        Face("walker_dance");
        it.Play("rave");
        var beat = it.Clips["rave"].Seconds / 2;
        for (var t = 0.0; t < WalkerData.Dance; t += beat)
        {
            _body.VisitHop();
            if (!await Pause(beat)) return false;
        }
        it.Rest();
        SayWalker("wave");
        var toward = it.X > _body.CentreX;
        if (!await She((she, done) => she.VisitSide(toward, done))) return false;
        if (!await Both(It((w, done) => w.Play("wave", done)), She((she, done) => she.VisitWave(1.6, done)))) return false;
        WalkerPhase = "leave";
        if (!await It((w, done) => w.FaceSide(WayOut(), done))) return false;
        Latch("gone");
        var gone = It((w, done) => w.RollAway(done));
        await She((she, done) => she.VisitWave(2.4, done));
        if (_body.Visiting) await She((she, done) => she.VisitFront(done));
        await gone;
        return true;                                                     // (gone is gone, whether she saw it or not)
    }

    /// <summary>Off the way it came, but not over her if the other edge will do.</summary>
    bool WayOut()
    {
        var away = _walker!.X > _body.CentreX;
        var screen = _body.UsableRect();
        bool Free(bool right) => !_body.Screens().Any(s => s.HasPoint(new Vector2I(right ? screen.End.X + 20 : screen.Position.X - 20, screen.End.Y - 40)));
        return Free(away) || !Free(!away) ? away : !away;
    }

    /// <summary>She does not come back: it leaves her things and goes.</summary>
    async Task LeaveWithoutHer()
    {
        WalkerPhase = "leave";
        await It((w, done) => w.FaceFront(done));
        Latch("leave");
        await It((w, done) => w.Play("sad", done));
        HandOverLate(WalkerScene);
        await It((w, done) => w.FaceSide(WayOut(), done));
        await It((w, done) => w.RollAway(done));
    }

    void EndWalker()
    {
        _walkerRun++;
        ReleaseWalkerWaits();
        if (Owed.For(WalkerScene) != null) HandOverLate(WalkerScene);
        WalkerPhase = "";
        _walkerBubble?.Fade();
        _walker?.PutAway();
        _body.EndVisit();
        Changed?.Invoke();
    }

    /// <summary>Hidden, something full-screen, switched off: it is gone at once, and what it had for her is hers.</summary>
    void CutWalker()
    {
        if (WalkerHere) EndWalker();
    }

    // ---- while it is here ------------------------------------------------------------------------

    void OnWalkerForeground(Platform.WindowId id)
    {
        if (!WalkerHere) return;
        SyncWalker();
        RaiseWalker();
    }

    /// <summary>She was hidden, or something full-screen came.</summary>
    public void SyncWalker()
    {
        if (WalkerHere && WalkerHidden) CutWalker();
    }

    void RaiseWalker()
    {
        if (_walker is { InUse: true }) _sensor.RaiseOverlay(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, _walker.GetWindowId()));
    }

    void OnWalkerClicked(bool right)
    {
        if (!WalkerHere || _walker == null) return;
        if (right)
        {
            // "goodbye for today": the gift and the goodbye, nothing else
            if (_walkerHurry || WalkerPhase is "bye" or "leave" or "gift") return;
            _walkerHurry = true;
            if (_body.Visiting) ReleaseWalkerWaits();
            return;
        }
        var now = Seconds();
        _walkerPokes = now - _walkerPokedAt < 6 ? _walkerPokes + 1 : 1;
        _walkerPokedAt = now;
        var cross = _walkerPokes > 3;
        if (_walker.Playing == "calm") _walker.Play(cross ? "offended" : _rng.Randf() < 0.6f ? "giggle" : "wave", _walker.Rest);
        if (!_walkerBubble!.Showing) Latch(cross ? "poke" : "click");
    }

    void SayWalker(string moment)
    {
        if (_body.Asleep || Active == null || WalkerData.Lines.GetValueOrDefault(moment) is not { Length: > 0 } lines) return;
        SayAfter(MomentLine("walker_" + moment) ?? lines[_rng.RandiRange(0, lines.Length - 1)], 5);
    }

    /// <summary>The machine speaks, in a bubble of its own. Silent like her until the contract is signed.</summary>
    void Latch(string moment, string thing = "")
    {
        if (Active == null || _walkerBubble == null || _walker is not { InUse: true }) return;
        var lines = _rng.Randf() < 0.6f ? WalkerData.Latch.GetValueOrDefault($"{moment}_{Mischief}") : null;
        lines ??= WalkerData.Latch.GetValueOrDefault(moment);
        if (lines is not { Length: > 0 }) return;
        LastLatchLine = lines[_rng.RandiRange(0, lines.Length - 1)].Replace("{thing}", thing);
        _walkerBubble.Say(LastLatchLine);
    }

    // ---- for the debug window --------------------------------------------------------------------

    public string WalkerSummary() => WalkerHere
        ? $"here: {WalkerPhase}, it plays \"{_walker!.Playing}\", she: {(_body.VisitDoing.Length > 0 ? _body.VisitDoing : "away")}; race: {(LastRace.Length > 0 ? LastRace : "none yet")}; still owed: {Drack.Words(Owed.For(WalkerScene)?.Copper ?? 0)}, {string.Join(", ", Owed.For(WalkerScene)?.Finds ?? Array.Empty<string>())}"
        : $"not here; visits are {(_walkersOn ? "on" : "off (settings)")}, {(_walkerWanted ? "one is due on her next pause" : $"the next is due in {(_walkerNext - WalkerClock()) / 86400:0.0} days")}; just now: {(WalkerWaits is { Length: > 0 } why ? why : "it could come")}";

    /// <summary>Debug: it comes now. <paramref name="from"/>: "" the whole visit, else "sync", "race", "gift" or "bye": straight to that after the hello.</summary>
    public string DebugWalker(string from = "")
    {
        if (_walker == null) return "no walking machine in this mode";
        if (PlantStage >= 0 && !MeteorHere) ClearPlant("");
        if (WalkerWaits is { Length: > 0 } why) return why;
        var next = _walkerNext;
        if (!WalkerComes()) return "no room beside her, or she is on the move: press again";
        _walkerNext = next;                                              // (a visit asked for does not put off the next real one)
        SaveWalker();
        SetWalkerClock();
        (_walkerSynced, _walkerRaced, _walkerHurry) = (from is "race" or "gift" or "bye", from is "gift" or "bye", false);
        if (from == "bye") HandOver(WalkerScene);
        return $"here it comes, over the {(_walkerSide < 0 ? "left" : "right")} edge";
    }

    /// <summary>Debug: goodbye for today, as with a right-click on it.</summary>
    public string DebugWalkerBye()
    {
        if (!WalkerHere) return "it is not here";
        OnWalkerClicked(true);
        return "it gives her its gift and leaves";
    }

    public string DebugWalkerGone()
    {
        if (!WalkerHere) return "it is not here";
        CutWalker();
        return "gone; what it had for her is hers";
    }
}
