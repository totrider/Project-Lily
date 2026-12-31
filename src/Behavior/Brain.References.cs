using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Body;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>
/// Her nods to games, films and running jokes (<see cref="References"/>): now and then one takes the place of an ordinary line at the
/// same moment, a window that has one gets it, a hard landing may get one, and every so often she says one out of the blue.
/// One-shot timers and events only.
/// </summary>
public partial class Brain
{
    /// <summary>Her references (set before she enters the tree; empty = she never makes one).</summary>
    public References Refs { get; set; } = new();
    /// <summary>The reference she used last (for the debug window and the self-test).</summary>
    public References.Entry? LastReference { get; private set; }
    /// <summary>The moment that reference was for.</summary>
    public string LastMoment { get; private set; } = "";
    /// <summary>Chance she has something to say when a throw ends (cheeky and gremlin only).</summary>
    public double HardLandingChance { get; set; } = 0.4;
    /// <summary>Chance she says a reference as she starts to dig ("dig"), goes into hiding ("hide") or looks out of it ("peek").</summary>
    public double DigSayChance { get; set; } = 0.3;
    public double HideSayChance { get; set; } = 0.3;
    public double PeekSayChance { get; set; } = 0.3;
    /// <summary>The chance that a reference is said as she begins to draw the bow (moment "aim"; arrows with lines of their own say those instead).</summary>
    public double AimSayChance { get; set; } = 0.25;
    /// <summary>The chance she calls out a showy move with a weapon (moments "special_leap", "special_spin", "special_rising", "special_slam", "special_plant", "special_hook", "special_pounce").</summary>
    public double SpecialSayChance { get; set; } = 0.6;

    Timer _musing = null!;
    WindowInfo? _frontInfo;                       // the window in front, kept only while Clause 3 lets her read titles (themes look at it)
    string _tumbleKind = "";

    void InitReferences()
    {
        _musing = new Timer { OneShot = true };
        AddChild(_musing);
        _musing.Timeout += OnMusing;
        _body.TumbleEnded += OnThrowEnded;
        _body.DigStruck += OnDigStruck;
        _body.HideMoment += OnHideMoment;
        _body.SpecialMove += OnSpecialMove;
        ScheduleMusing();
    }

    void ExitReferences()
    {
        _body.TumbleEnded -= OnThrowEnded;
        _body.DigStruck -= OnDigStruck;
        _body.HideMoment -= OnHideMoment;
        _body.SpecialMove -= OnSpecialMove;
    }

    /// <summary>The first strike of a dig: now and then a word about digging (short: the find gets its own line).</summary>
    void OnDigStruck(int number)
    {
        if (number == 1 && !_bubble.Showing) SayReference("dig", DigSayChance, turn: Turn.Now);
    }

    /// <summary>Gone behind a window ("hide"), or looking out from behind it ("peek").</summary>
    void OnHideMoment(string kind)
    {
        if (!_bubble.Showing) SayReference(kind, kind == "peek" ? PeekSayChance : HideSayChance, turn: Turn.Now);
    }

    /// <summary>A leap, a spin, a rising cut, a slam, a claw line swing or a pounce at the pointer: she shouts its name, unless she is saying something already.</summary>
    void OnSpecialMove(string move)
    {
        if (!_bubble.Showing) SayReference("special_" + move, SpecialSayChance, turn: Turn.Now);
    }

    /// <summary>
    /// A reference in place of her line about a find: "dig_junk" for junk, "dig_rare" from rare upwards, else "dig_find".
    /// Null when the dice or the data have none.
    /// </summary>
    string? FindReference(Finds.Find find)
    {
        var on = find.Junk ? "dig_junk" : find.Rarity >= 2 ? "dig_rare" : "dig_find";
        return Reference(on, ReferenceChance) is { } e ? e.Say[_rng.RandiRange(0, e.Say.Length - 1)] : null;
    }

    /// <summary>For a line said straight into the bubble (eating, diving, forging): now and then a reference's line for this moment, else null.</summary>
    string? MomentLine(string on, double? chance = null) => Reference(on, chance ?? ReferenceChance) is { } e ? e.Say[_rng.RandiRange(0, e.Say.Length - 1)] : null;

    /// <summary>A reference for this moment, if the dice and the data have one (a running gag: with the lines for how far it is).</summary>
    References.Entry? Reference(string on, double chance, WindowInfo? info = null, bool gamesOnly = false, string franchise = "")
    {
        if (chance < 1 && _rng.Randf() >= chance) return null;
        if (on != "window") info = Active?.Allows("windows") == true ? _frontInfo : null;     // which themes are in the air
        var day = JokeDay;          // on a joke day puns and the day's own lines come first
        var e = Refs.Pick(on, Now(), _rng.Randf, Mischief, info, gamesOnly, franchise,
            x => LunarFavour(x) * (day != null && (IsPun(x) || x.Season == day.Season) ? day.PunWeight : 1));
        if (e == null) return null;
        e = Refs.AsTold(e);
        Used(e, on);
        return e;
    }

    static bool IsPun(References.Entry e) => e.Franchise is "Dad jokes" or "Wordplay" or "April Fools";

    void Used(References.Entry e, string on, bool counts = true)
    {
        if (counts) Refs.Count(e);
        if (IsPun(e)) Punned();
        LastReference = e;
        LastMoment = on;
    }

    /// <summary>
    /// A reference for the window that came to the front. A window an entry names gets it with <see cref="References.WindowChance"/>;
    /// one that only fits a theme (a word like "dark" in its title) more rarely, so her ordinary remarks keep their place.
    /// </summary>
    bool SayWindowReference(WindowInfo info, bool gamesOnly)
    {
        if (_body.Asleep || Refs.Pick("window", Now(), _rng.Randf, Mischief, info, gamesOnly) is not { } e) return false;
        var chance = Refs.HasWindowEntry(info, gamesOnly) ? Refs.WindowChance : Refs.ThemeWindowChance;
        if (chance < 1 && _rng.Randf() >= chance) return false;
        e = Refs.AsTold(e);
        var name = _remarks.Name(info).Name;
        var lines = Quotable(e.Say, name);
        if (lines.Length == 0) return false;
        Used(e, "window");
        Say(lines, name);
        return true;
    }

    /// <summary>Says a reference for this moment; false when there was none (or the dice said no).</summary>
    bool SayReference(string on, double chance, string? title = null, double? seconds = null, WindowInfo? info = null, bool gamesOnly = false, Turn turn = Turn.Wait)
    {
        if (_body.Asleep || Reference(on, chance, info, gamesOnly) is not { } e) return false;
        Say(e.Say, title, seconds: seconds, turn: turn);
        return true;
    }

    void ScheduleMusing()
    {
        var (min, max) = Refs.MusingSeconds;
        _musing.Start(Math.Max(1, _rng.RandfRange((float)min, (float)max)) * (Mischief == "angelic" ? 2 : 1));
    }

    /// <summary>Out of the blue: only when signed, and never over another line or in the middle of something.</summary>
    void OnMusing()
    {
        ScheduleMusing();
        if (Active == null || _busy || _bubble.Showing || _body.Tumbling || _body.State == BodyController.BodyState.Carried) return;
        SayReference("idle", 1);
    }

    void OnThrowEnded()
    {
        if (_tumbleKind == "thrown" && Pesters && !_body.RodeSled) SayReference("landed_hard", HardLandingChance);
        _tumbleKind = "";
    }

    /// <summary>What she would say at this moment if the dice said yes (the self-test).</summary>
    public References.Entry? PickForTest(string on) => Reference(on, 1);

    /// <summary>The out-of-the-blue timer ran out (the self-test calls this instead of waiting).</summary>
    public void TriggerMusingForTest() => OnMusing();

    /// <summary>Debug: a reference for this moment now (the season counts, the dice do not). "window" uses the last window she saw.</summary>
    public string DebugReferenceOn(string on)
    {
        var info = !LastForeign.IsNone ? _sensor.GetInfo(LastForeign) : (WindowInfo?)null;
        if (on == "window" && info == null) return "no window seen yet: click another program first";
        var e = Refs.Pick(on, Now(), _rng.Randf, Mischief, info);
        if (e == null) return on == "window" ? $"no reference matches \"{info!.Value.Title}\"" : $"no reference for '{on}' (now, at this mischief level)";
        return DebugSay(e, info, on);
    }

    /// <summary>Debug: a line of this franchise now, whatever the moment, season or mischief level.</summary>
    public string DebugReferenceOf(string franchise)
    {
        var all = Refs.Entries.Where(e => e.Franchise == franchise).ToList();
        return all.Count == 0 ? $"no reference of {franchise}" : DebugSay(all[_rng.RandiRange(0, all.Count - 1)], null, "");
    }

    /// <summary>Debug: a line of this theme now, whether the theme is on or not.</summary>
    public string DebugReferenceOfTheme(string theme)
    {
        var all = Refs.Entries.Where(e => e.Theme == theme).ToList();
        return all.Count == 0 ? $"no reference in the theme {theme}" : DebugSay(all[_rng.RandiRange(0, all.Count - 1)], null, "");
    }

    readonly Dictionary<string, int> _rehearsed = new();

    /// <summary>Debug: the next telling of a running gag (only rehearsed: her own count stays).</summary>
    public string DebugGag(string gag)
    {
        var all = Refs.Entries.Where(e => e.Gag == gag && e.Counts).ToList();
        return all.Count == 0 ? $"no gag '{gag}'" : DebugSay(all[_rng.RandiRange(0, all.Count - 1)], null, "");
    }

    /// <summary>Debug: how often she has told each running gag by herself.</summary>
    public string GagSummary() => "told so far: " + string.Join(", ", Refs.Gags.Select(g => $"{g} {Refs.Told(g)}"));

    /// <summary>Debug: all running gags start over.</summary>
    public string DebugForgetGags()
    {
        _rehearsed.Clear();
        Refs.ForgetGags();
        return "every running gag starts from the beginning";
    }

    string DebugSay(References.Entry e, WindowInfo? info, string on)
    {
        // a gag asked for here moves on from press to press, but her own count of it stays as it was
        var time = 0;
        if (e.Gag.Length > 0)
        {
            time = _rehearsed.GetValueOrDefault(e.Gag, Refs.Told(e.Gag)) + 1;
            if (e.Counts) _rehearsed[e.Gag] = time;
        }
        e = Refs.AsTold(e, time);
        Used(e, on.Length > 0 ? on : e.On[0], counts: false);
        e = e with { Say = e.Say.Select(l => l.Replace("{x}", "hungry").Replace("{crop}", "potato").Replace("{dish}", "mash")).ToArray() };
        Say(e.Say, info is { } w ? _remarks.Name(w).Name : "Example", turn: Turn.Now);
        return $"{e.Franchise} ({(time > 0 ? $"gag '{e.Gag}', time {time}, " : "")}{(e.Subtle ? "subtle" : "overt")}, on {string.Join("/", e.On)}{(e.Theme.Length > 0 ? ", theme " + e.Theme : "")}{(e.Season.Length > 0 ? ", " + e.Season : "")}): {_bubble.Text}";
    }
}
