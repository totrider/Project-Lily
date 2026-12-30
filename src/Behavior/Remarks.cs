using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>Her lines and the rules that pick them, loaded from assets/data/remarks.json (words are data, not code).</summary>
public sealed class Remarks
{
    public const string Path = "res://assets/data/remarks.json";

    /// <summary>A kind of window: what it is (in words, for the language model), how it is recognised and what she says about it.
    /// A line with {title} quotes what the user is doing there.</summary>
    public sealed record Rule(string Kind, string What, string[] Match, string[] Say);

    readonly List<Rule> _rules = new();
    readonly HashSet<string> _games = new(StringComparer.OrdinalIgnoreCase);
    string[] _ignored = Array.Empty<string>();

    public string[] GenericWindow { get; private set; } = Array.Empty<string>();
    readonly HashSet<string> _appNames = new();
    public string[] GameSay { get; private set; } = Array.Empty<string>();
    public string[] IgnoredSay { get; private set; } = Array.Empty<string>();
    public string[] GremlinIgnoredSay { get; private set; } = Array.Empty<string>();
    public string[] PokeSay { get; private set; } = Array.Empty<string>();
    public string[] PokeMissSay { get; private set; } = Array.Empty<string>();
    public string[] StealMissSay { get; private set; } = Array.Empty<string>();
    public string[] StealSay { get; private set; } = Array.Empty<string>();
    /// <summary>She snatched it in the middle of a claw line swing / off the cord she reeled it in on.</summary>
    public string[] StealSwingSay { get; private set; } = Array.Empty<string>();
    public string[] StealReelSay { get; private set; } = Array.Empty<string>();
    public string[] StealDoneSay { get; private set; } = Array.Empty<string>();
    public string[] StealLostSay { get; private set; } = Array.Empty<string>();
    public string[] GrabbedSay { get; private set; } = Array.Empty<string>();
    public string[] ReleasedSay { get; private set; } = Array.Empty<string>();
    /// <summary>When a nap ends: "woken" (disturbed), "woken_angelic", "wake" (by herself).</summary>
    public Dictionary<string, string[]> NapSay { get; private set; } = new();
    /// <summary>What she cries while she is thrown about, sucked into the crystal and shot out of it.</summary>
    public string[] TumbleSay { get; private set; } = Array.Empty<string>();
    public string[] SuckSay { get; private set; } = Array.Empty<string>();
    public string[] PopSay { get; private set; } = Array.Empty<string>();
    /// <summary>What she says on the scroll: by clause id when a box is ticked / unticked, by option id when mischief changes, and when signing.</summary>
    /// <summary>What she says about what is done to her while she is held: spun, spun_hard, upside_down, shaken, release_dizzy.</summary>
    public Dictionary<string, string[]> HandledSay { get; private set; } = new();
    public Dictionary<string, string[]> ContractTickOn { get; private set; } = new();
    public Dictionary<string, string[]> ContractTickOff { get; private set; } = new();
    public Dictionary<string, string[]> ContractMischief { get; private set; } = new();
    public string[] ContractAllOn { get; private set; } = Array.Empty<string>();
    public string[] ContractSigned { get; private set; } = Array.Empty<string>();
    /// <summary>Closing words after the signing, said in order (at most three).</summary>
    public string[] ContractWrapUp { get; private set; } = Array.Empty<string>();
    public string[] ContractSignedNone { get; private set; } = Array.Empty<string>();
    public string[] ContractSignedAll { get; private set; } = Array.Empty<string>();
    public string[] ContractClosedEarly { get; private set; } = Array.Empty<string>();
    /// <summary>The naming clause: her word for the user changed / went back to her own / is the same as her word for everybody else; the word for other people changed.</summary>
    public string[] ContractName { get; private set; } = Array.Empty<string>();
    public string[] ContractNameDefault { get; private set; } = Array.Empty<string>();
    public string[] ContractNameSame { get; private set; } = Array.Empty<string>();
    public string[] ContractOthers { get; private set; } = Array.Empty<string>();
    /// <summary>By sky: storm, snow, rain, fog, hot, cold, clear. {title} = the town, {temp} = degrees.</summary>
    public Dictionary<string, string[]> WeatherSay { get; private set; } = new();
    /// <summary>By how warm it is (freezing, cold, cool, mild, warm, hot): a line about the temperature for when the sky itself has nothing to say. {title} = the town, {temp} = degrees.</summary>
    public Dictionary<string, string[]> WeatherTemp { get; private set; } = new();
    /// <summary>What to wear, by rain / snow / storm (wet weather wins) or else by how warm it is. {temp} = degrees.</summary>
    public Dictionary<string, string[]> WeatherWear { get; private set; } = new();
    /// <summary>By part of the day (morning, midday, evening, night): the few words that open her scheduled sky update.</summary>
    public Dictionary<string, string[]> WeatherSlot { get; private set; } = new();
    public string[] TypingStreakSay { get; private set; } = Array.Empty<string>();
    public string[] TypingLateSay { get; private set; } = Array.Empty<string>();
    public string[] TypingFastSay { get; private set; } = Array.Empty<string>();
    public string[] TypingBreakSay { get; private set; } = Array.Empty<string>();

    static string[] Strings(Godot.Collections.Dictionary d, string key) =>
        d.ContainsKey(key) ? d[key].AsGodotArray().Select(v => v.AsString()).ToArray() : Array.Empty<string>();

    static Dictionary<string, string[]> Group(Godot.Collections.Dictionary d, string key)
    {
        var result = new Dictionary<string, string[]>();
        if (d.ContainsKey(key))
            foreach (var (k, v) in d[key].AsGodotDictionary()) result[k.AsString()] = v.AsGodotArray().Select(x => x.AsString()).ToArray();
        return result;
    }

    public static Remarks Load(string path = Path)
    {
        var r = new Remarks();
        using var f = FileAccess.Open(path, FileAccess.ModeFlags.Read);
        if (f == null) return r;
        var d = Json.ParseString(f.GetAsText()).AsGodotDictionary();
        if (d == null) return r;
        if (d.ContainsKey("window_rules"))
            foreach (var v in d["window_rules"].AsGodotArray())
            {
                var rule = v.AsGodotDictionary();
                r._rules.Add(new Rule(rule["kind"].AsString(), rule["what"].AsString(), Strings(rule, "match"), Strings(rule, "say")));
            }
        foreach (var g in Strings(d, "game_programs")) r._games.Add(g);
        r._ignored = Strings(d, "ignore_windows");
        foreach (var a in Strings(d, "app_names")) r._appNames.Add(a.ToLowerInvariant());
        r.GenericWindow = Strings(d, "generic_window");
        r.GameSay = Strings(d, "game_say");
        r.IgnoredSay = Strings(d, "ignored_say");
        r.GremlinIgnoredSay = Strings(d, "gremlin_ignored_say");
        r.PokeSay = Strings(d, "poke_say");
        r.PokeMissSay = Strings(d, "poke_miss_say");
        r.StealMissSay = Strings(d, "steal_miss_say");
        r.StealSay = Strings(d, "steal_say");
        r.StealSwingSay = Strings(d, "steal_swing_say");
        r.StealReelSay = Strings(d, "steal_reel_say");
        r.StealDoneSay = Strings(d, "steal_done_say");
        r.StealLostSay = Strings(d, "steal_lost_say");
        r.GrabbedSay = Strings(d, "grabbed_say");
        r.ReleasedSay = Strings(d, "released_say");
        r.TumbleSay = Strings(d, "tumble_say");
        r.SuckSay = Strings(d, "suck_say");
        r.PopSay = Strings(d, "pop_say");
        r.WeatherSay = Group(d, "weather_say");
        r.WeatherTemp = Group(d, "weather_temp");
        r.WeatherWear = Group(d, "weather_wear");
        r.WeatherSlot = Group(d, "weather_slot");
        r.HandledSay = Group(d, "handled_say");
        r.NapSay = Group(d, "nap_say");
        r.ContractTickOn =Group(d, "contract_tick_on");
        r.ContractTickOff = Group(d, "contract_tick_off");
        r.ContractMischief = Group(d, "contract_mischief");
        r.ContractAllOn = Strings(d, "contract_all_on");
        r.ContractSigned = Strings(d, "contract_signed");
        r.ContractSignedNone = Strings(d, "contract_signed_none");
        r.ContractWrapUp = Strings(d, "contract_wrapup");
        r.ContractSignedAll = Strings(d, "contract_signed_all");
        r.ContractClosedEarly = Strings(d, "contract_closed_early");
        r.ContractName = Strings(d, "contract_name");
        r.ContractNameDefault = Strings(d, "contract_name_default");
        r.ContractNameSame = Strings(d, "contract_name_same");
        r.ContractOthers = Strings(d, "contract_others");
        r.TypingStreakSay =Strings(d, "typing_streak_say");
        r.TypingLateSay = Strings(d, "typing_late_say");
        r.TypingFastSay = Strings(d, "typing_fast_say");
        r.TypingBreakSay = Strings(d, "typing_break_say");
        return r;
    }

    public bool IsGame(string program) => program.Length > 0 && _games.Contains(program);

    /// <summary>Windows she never remarks on (system windows that slip past the sensor's own test): match words as in the window rules.</summary>
    public bool IsIgnored(WindowInfo info) => _ignored.Length > 0 && Matches(info, _ignored);

    /// <summary>What the user is doing in this window, without the program's and site's own names (never shortened).</summary>
    public WindowName.Parts Name(WindowInfo info) => WindowName.Read(info.Title, info.Program, _appNames);

    /// <summary>
    /// The kind of window this is, or null. The program and the program / site names in the title decide first (a web page
    /// about spreadsheets is a web page); the whole title only when those say nothing. A plain word must be a whole word.
    /// </summary>
    public Rule? ForWindow(WindowInfo info)
    {
        var own = new WindowInfo(Name(info).Apps, info.Program);
        return _rules.FirstOrDefault(r => Matches(own, r.Match)) ?? _rules.FirstOrDefault(r => Matches(info, r.Match));
    }

    /// <summary>Does one of the match words fit this window? A plain word must be a whole word of the title or the program; others are looked for inside.</summary>
    public static bool Matches(WindowInfo info, IEnumerable<string> match)
    {
        var words = new HashSet<string>(Tokens(info.Title).Concat(Tokens(info.Program)), StringComparer.OrdinalIgnoreCase);
        var hay = (info.Title + " " + info.Program).ToLowerInvariant();
        foreach (var m in match)
        {
            var plain = m.All(char.IsLetterOrDigit);
            if (plain ? words.Contains(m) : hay.Contains(m.ToLowerInvariant())) return true;
        }
        return false;
    }

    static IEnumerable<string> Tokens(string s) =>
        s.Split(new[] { ' ', '-', '_', '.', '(', ')', '[', ']', ':', '|', '/', '\\', ',' }, StringSplitOptions.RemoveEmptyEntries);
}
