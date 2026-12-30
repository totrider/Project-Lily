using System;
using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// Curious about Steam (the games clause only): while Steam is the window in front she notices which part of it the user is
/// looking at (store front, a sale, a game's page, the cart, the library...) and now and then says something, and when the
/// store is opened she may come over and stand in the Steam window; a game started from Steam or ended gets a word too.
/// What Steam shows comes from <see cref="ISteamWatch"/>: the start of a page's title at once, its address a few seconds
/// later. She waits for the address when one is to come (a profile and the community hub look the same until then) and
/// makes do with the title if none does. Events and one-shot timers only.
/// </summary>
public partial class Brain
{
    /// <summary>What Steam is showing. Null: she knows nothing about Steam.</summary>
    public ISteamWatch? Steam { get; set; }

    /// <summary>Page kinds and lines (assets/data/steam.json).</summary>
    public SteamPages SteamData { get; set; } = SteamPages.Load();

    /// <summary>Overrides for tests and the debug window: null = as the data says.</summary>
    public double? SteamCooldown { get; set; }
    public double? SteamChance { get; set; }
    public double? SteamVisitChance { get; set; }
    public double? SteamSettle { get; set; }
    public double? SteamDetailWait { get; set; }
    public double? SteamPlayChance { get; set; }

    /// <summary>The kind of Steam page she noticed last ("" = none), and the name that went with it.</summary>
    public string SteamKind { get; private set; } = "";
    public string SteamName { get; private set; } = "";

    /// <summary>The game started from Steam that is running now ("" = none, or one she cannot name).</summary>
    public string SteamPlaying { get; private set; } = "";

    Timer _steamSettle = null!, _steamVisit = null!;
    SteamView _steamView;
    bool _steamWasBrowser;
    double _steamSaid = -1e9, _steamVisited = -1e9;

    void InitSteam()
    {
        _steamSettle = new Timer { OneShot = true };
        AddChild(_steamSettle);
        _steamSettle.Timeout += OnSteamSettled;
        _steamVisit = new Timer { OneShot = true };
        AddChild(_steamVisit);
        _steamVisit.Timeout += OnSteamVisitSettled;
        if (Steam != null) { Steam.Changed += OnSteamView; Steam.PlayingChanged += OnSteamPlaying; }
        RefreshSteam();
    }

    /// <summary>The watch on Steam follows the contract: on only while it is signed with the games clause ticked.</summary>
    void RefreshSteam() => Steam?.SetWatch(SteamAllowed);

    /// <summary>Signed with the games clause ticked, and not in streamer mode (Steam shows the account's name, cart and library).</summary>
    bool SteamAllowed => !StreamerOn && Active?.Allows("games") == true;

    void OnSteamView(SteamView view)
    {
        if (!SteamAllowed) { Steam?.SetWatch(false); return; }
        // clicking from one part of Steam to another hides and shows its browser and loads a page or two on the way:
        // she waits until it has been still for a moment and looks at what is there then
        var settle = Math.Max(0.05, SteamSettle ?? SteamData.SettleSeconds);
        var sameView = view.Browser == _steamView.Browser && view.Title == _steamView.Title;
        _steamView = view;
        if (view.Address.Length > 0)
        {
            _steamSettle.Start(Math.Min(settle, 0.5));                              // all there is to know: a moment, in case more follows
            return;
        }
        // the address is still to come: wait for it, and only make do with the title if it does not
        _steamSettle.Start(Steam?.Detailed == true ? Math.Max(settle, SteamDetailWait ?? SteamData.DetailSeconds) : settle);
        if (!sameView) _steamVisit.Start(settle);                                   // coming over does not need the address
    }

    // the view has been still for a moment: if the store was just opened she may come over
    void OnSteamVisitSettled()
    {
        if (!SteamAllowed || Steam == null || !SteamInFront()) return;
        var came = _steamView.Browser && !_steamWasBrowser;
        _steamWasBrowser = _steamView.Browser;
        var now = Seconds();
        if (came && now - _steamVisited >= SteamData.VisitCooldown && _rng.Randf() < (SteamVisitChance ?? SteamData.VisitChance) && VisitSteam())
        {
            _steamVisited = now;
            Decide("Steam: the store was opened, she comes over");
        }
    }

    /// <summary>A game was started from Steam (its app id) or the one being played ended (0).</summary>
    void OnSteamPlaying(int appId)
    {
        if (!SteamAllowed || Steam == null) { Steam?.SetWatch(false); return; }
        var ended = SteamPlaying;
        _steamPlayingId = appId;
        SteamPlaying = appId > 0 ? Steam.AppName(appId) : "";
        var name = appId > 0 ? SteamPlaying : ended;
        var lines = appId > 0 ? SteamData.PlayStart : SteamData.PlayEnd;
        var what = appId > 0 ? $"Steam: a game was started ({(name.Length > 0 ? name : appId.ToString())})" : $"Steam: the game ended ({name})";
        if (name.Length == 0 || lines.Count == 0) { Decide($"{what}: she cannot name it, says nothing"); return; }
        if (_rng.Randf() > (SteamPlayChance ?? SteamData.PlayChance)) { Decide($"{what}: noticed, nothing to say"); return; }
        _steamSaid = Seconds();
        Decide($"{what}: she says something");
        Say(lines, name);
        Face("game");
    }

    // lines that name something are only for when she has a name
    static System.Collections.Generic.IReadOnlyList<string> SteamLines(SteamPages.Page page, string name) =>
        name.Length > 0 ? page.Say : page.Say.FindAll(l => !l.Contains("{title}"));

    bool SteamInFront()
    {
        var front = _sensor.GetForeground();
        if (front.IsNone) return false;
        var program = _sensor.GetInfo(front).Program;
        return SteamData.Programs.Exists(p => string.Equals(p, program, StringComparison.OrdinalIgnoreCase));
    }

    void OnSteamSettled()
    {
        if (!SteamAllowed || Steam == null) return;
        if (!SteamInFront()) { Decide("Steam changed its page, but it is not the window in front"); return; }
        if (SteamData.Classify(_steamView, Steam.PersonaNames, SteamFacts()) is not { } found) return;
        var (page, name) = found;
        SteamRemember(page, name);
        if (page.Kind == SteamKind && name == SteamName) return;                  // the same thing as before: nothing new to notice
        SteamKind = page.Kind;
        SteamName = name;
        var now = Seconds();
        var what = name.Length > 0 ? $"Steam: {page.Kind} ({name})" : $"Steam: {page.Kind}";
        var cooldown = SteamCooldown ?? SteamData.Cooldown;
        if (now - _steamSaid < cooldown) { Decide($"{what}: quiet for another {cooldown - (now - _steamSaid):0} s"); return; }
        if (_rng.Randf() > (SteamChance ?? page.Chance)) { Decide($"{what}: noticed, nothing to say (chance {page.Chance:P0})"); return; }
        var lines = SteamLines(page, name);
        if (lines.Count == 0) return;
        _steamSaid = now;
        Decide($"{what}: she says something");
        Say(lines, name);
        Face("game");
    }

    /// <summary>She comes over to stand in the Steam window: onto one of its ledges (by claw line if it reaches, else a hop).</summary>
    bool VisitSteam()
    {
        if (_sensor is not LedgeSensor ledges || !_body.CanAct) return false;
        var front = _sensor.GetForeground();
        WindowId target = WindowId.None;
        foreach (var l in ledges.LedgesOf(front))
        {
            if (l == _body.Perch) return false;                                   // she is there already
            if (target.IsNone || ledges.IsQuiet(l)) target = l;
        }
        if (target.IsNone || _body.OffLimits(target)) return false;
        return _body.HookTo(target) || _body.PerchOn(target);
    }

    /// <summary>Debug: what she would say about a kind of Steam page, now, whatever the contract, cooldown and chance say.</summary>
    public string DebugSteam(string kind)
    {
        if (SteamData.Of(kind) is not { } page) return $"no Steam page kind '{kind}' in steam.json";
        if (page.Say.Count == 0) return $"'{kind}' has no lines";
        var (name, whose) = page.Name == "after_colons" ? ("Someone", "a made-up name") : SteamSample(page.Yours);
        Say(page.Named ? page.Say.FindAll(l => l.Contains("{title}")) is { Count: > 0 } named ? named : page.Say : page.Say, page.Named ? name : null, turn: Turn.Now);
        Face("game");
        return page.Named ? $"Steam, {kind}: said, with {whose} as the example ({name})" : $"Steam, {kind}: said";
    }

    /// <summary>Debug: what she says when a game is started from Steam, or ends.</summary>
    public string DebugSteamPlaying(bool start)
    {
        var lines = start ? SteamData.PlayStart : SteamData.PlayEnd;
        if (lines.Count == 0) return "steam.json has no lines for that";
        var (name, whose) = SteamSample(true);
        Say(lines, name, turn: Turn.Now);
        Face("game");
        return (start ? "Steam, a game was started: said" : "Steam, the game ended: said") + $", with {whose} as the example ({name})";
    }

    public string DebugSteamVisit() =>
        VisitSteam() ? "she comes over to stand in the window in front" : "she cannot: the window in front has no ledge (is it Steam, with Clause 3 or 4 on?), or she is busy or there already";

    /// <summary>Debug: what the watch on Steam is doing.</summary>
    public string SteamStatus() =>
        Steam == null ? "no watch on Steam in this mode"
        : (Steam is SteamWatchLog log ? log.Status : "a pretend Steam") + (SteamKind.Length > 0 ? $"; she last noticed: {SteamKind} {SteamName}" : "")
          + (Steam is SteamWatchLog games ? $"; {games.LibraryStatus}" : "")
          + (SteamPlaying.Length > 0 ? $"; being played: {SteamPlaying}" : "")
          + (_steamSeen.Length > 0 ? $"; last seen in the shop: {_steamSeen}" : "") + (_steamCart.Name.Length > 0 ? $"; seen going into the cart: {_steamCart.Name}" : "");
}
