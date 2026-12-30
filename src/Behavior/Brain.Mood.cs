using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Godot;
using Lily.Platform;

namespace Lily.Behavior;

/// <summary>The rules of her mood, from assets/data/mood.json (the file explains every number).</summary>
public sealed class MoodRules
{
    public const string Path = "res://assets/data/mood.json";

    public sealed record Context(double Interest, double Bore, double Patience, double Restless);
    public sealed record Act(double Cost, double Fun);
    public sealed record LeanRule(double Relaxed, double Bored, double Tired, double Naughty, double Fresh, double Floor, double Top);

    public double StartInterest, StartBoredom = 0.15, StartEnergy = 1, StartNaughtiness;
    public double InterestRise = 0.3, InterestFall = 0.15, Soothe = 0.12, Calm = 0.035, RestStanding = 0.012, RestSitting = 0.05, RestNapping = 0.2;
    public double Reserve = 1.3, TiredBelow = 0.4, IdleSeconds = 180, TypingLingerSeconds = 45, BreakMinutes = 6;
    public readonly Dictionary<string, Context> Contexts = new();
    public readonly Dictionary<string, Act> Acts = new();
    public readonly Dictionary<string, double> Rough = new();
    public readonly Dictionary<string, LeanRule> Lean = new();
    readonly HashSet<string> _videoPrograms = new(StringComparer.OrdinalIgnoreCase);
    readonly List<Regex> _videoTitles = new();

    /// <summary>True when the window is a video player, or its title names a video site (whole words).</summary>
    public bool IsVideo(string title, string program) =>
        _videoPrograms.Contains(program) || _videoTitles.Any(r => r.IsMatch(title));

    public static MoodRules Load(string path = Path)
    {
        var m = new MoodRules();
        if (!FileAccess.FileExists(path)) return m;
        var d = Json.ParseString(FileAccess.GetFileAsString(path)).AsGodotDictionary();
        double Num(Godot.Collections.Dictionary from, string key, double fallback) => from.ContainsKey(key) ? from[key].AsDouble() : fallback;
        Godot.Collections.Dictionary Part(string key) => d.ContainsKey(key) ? d[key].AsGodotDictionary() : new Godot.Collections.Dictionary();
        var start = Part("start");
        m.StartInterest = Num(start, "interest", m.StartInterest);
        m.StartBoredom = Num(start, "boredom", m.StartBoredom);
        m.StartEnergy = Num(start, "energy", m.StartEnergy);
        m.StartNaughtiness = Num(start, "naughtiness", m.StartNaughtiness);
        m.InterestRise = Num(d, "interest_rise", m.InterestRise);
        m.InterestFall = Num(d, "interest_fall", m.InterestFall);
        m.Soothe = Num(d, "soothe", m.Soothe);
        m.Calm = Num(d, "calm", m.Calm);
        m.RestStanding = Num(d, "rest_standing", m.RestStanding);
        m.RestSitting = Num(d, "rest_sitting", m.RestSitting);
        m.RestNapping = Num(d, "rest_napping", m.RestNapping);
        m.Reserve = Math.Max(1, Num(d, "reserve", m.Reserve));
        m.TiredBelow = Math.Max(0.01, Num(d, "tired_below", m.TiredBelow));
        m.IdleSeconds = Num(d, "idle_seconds", m.IdleSeconds);
        m.TypingLingerSeconds = Num(d, "typing_linger_seconds", m.TypingLingerSeconds);
        m.BreakMinutes = Num(d, "break_minutes", m.BreakMinutes);
        foreach (var (k, v) in Part("contexts"))
        {
            var e = v.AsGodotDictionary();
            m.Contexts[k.AsString()] = new Context(Num(e, "interest", 0), Num(e, "bore", 0), Num(e, "patience", 0), Num(e, "restless", 0));
        }
        foreach (var (k, v) in Part("acts"))
        {
            var e = v.AsGodotDictionary();
            m.Acts[k.AsString()] = new Act(Num(e, "cost", 0), Num(e, "fun", 0));
        }
        foreach (var (k, v) in Part("rough")) m.Rough[k.AsString()] = v.AsDouble();
        foreach (var (k, v) in Part("lean"))
        {
            var e = v.AsGodotDictionary();
            m.Lean[k.AsString()] = new LeanRule(Num(e, "relaxed", 0), Num(e, "bored", 0), Num(e, "tired", 0), Num(e, "naughty", 0), Num(e, "fresh", 0), Num(e, "floor", 0), Num(e, "top", 10));
        }
        var video = Part("video");
        if (video.ContainsKey("programs")) foreach (var p in video["programs"].AsGodotArray()) m._videoPrograms.Add(p.AsString());
        if (video.ContainsKey("titles"))
            foreach (var t in video["titles"].AsGodotArray())
                m._videoTitles.Add(new Regex($@"(?<![\p{{L}}\p{{N}}]){Regex.Escape(t.AsString())}(?![\p{{L}}\p{{N}}])", RegexOptions.IgnoreCase));
        return m;
    }
}

// Her mood: four slow numbers (interest, boredom, energy, naughtiness) that lean what she does by herself one way or the
// other, always inside what the contract allows: they scale chances that exist, they never open a door the contract shut.
// Nothing ticks: the numbers are brought up to date, by the time that has passed, whenever something asks for them or
// something happens. What she is told to do from the debug window neither asks her mood nor costs her anything.
public partial class Brain
{
    /// <summary>Whether a newly made Brain has a mood (the quiet test switches it off for the tests that are not about it).</summary>
    public static bool MoodDefault { get; set; } = true;

    /// <summary>Off = every factor is 1 and nothing is counted.</summary>
    public bool MoodOn { get; set; } = MoodDefault;
    public MoodRules MoodRules { get; set; } = MoodRules.Load();

    /// <summary>0-1: what the user is doing holds her attention (she relaxes and watches).</summary>
    public double Interest { get; private set; }
    /// <summary>0-1: nothing holds her attention (she gets active, then troublesome).</summary>
    public double Boredom { get; private set; }
    /// <summary>0 to the reserve above 1: spent by what she does, won back by resting.</summary>
    public double Energy { get; private set; } = 1;
    /// <summary>0-1: from being thrown, shaken and spun; fades by itself.</summary>
    public double Naughtiness { get; private set; }
    /// <summary>What the user is doing, as she sees it: "game", "video", "fullscreen", "typing", "idle" or "" (nothing special).</summary>
    public string MoodContext { get; private set; } = "";
    /// <summary>True while a stretch of the same thing has outlasted her patience.</summary>
    public bool Restless => _breakLeft > 0;

    string _moodFront = "", _stretchOf = "";
    string? _moodPretend;
    double _moodAt = -1, _stretch, _breakLeft, _lastUserAct;
    bool _moodSitting, _moodNapping;

    void InitMood()
    {
        var r = MoodRules;
        Interest = r.StartInterest;
        Boredom = r.StartBoredom;
        Energy = r.StartEnergy;
        Naughtiness = r.StartNaughtiness;
        _moodAt = _lastUserAct = Seconds();
        _body.SatDown += MoodSat;
        _body.SitEnded += MoodStood;
        _body.NapBegan += MoodSlept;
        _body.NapEnded += MoodWoke;
        _body.Handled += MoodHandled;
        _body.TumbleBegan += MoodThrown;
        _body.Grabbed += MoodUserActs;
        _body.DidOnHerOwn += MoodDid;
        _sensor.PointerMoved += MoodUserActs;
        if (MoodOn) _body.Leaning = MoodLean;
    }

    void ExitMood()
    {
        _body.SatDown -= MoodSat;
        _body.SitEnded -= MoodStood;
        _body.NapBegan -= MoodSlept;
        _body.NapEnded -= MoodWoke;
        _body.Handled -= MoodHandled;
        _body.TumbleBegan -= MoodThrown;
        _body.Grabbed -= MoodUserActs;
        _body.DidOnHerOwn -= MoodDid;
        _sensor.PointerMoved -= MoodUserActs;
        if (_body.Leaning == MoodLean) _body.Leaning = null;
    }

    void MoodSat() { MoodTick(); _moodSitting = true; RestBegins(); }
    void MoodStood() { MoodTick(); _moodSitting = false; RestEnds(); }
    void MoodSlept() { MoodTick(); _moodNapping = true; RestBegins(); }
    void MoodWoke(bool cutShort) { MoodTick(); _moodNapping = false; RestEnds(); Changed?.Invoke(); }
    void MoodUserActs() => _lastUserAct = Seconds();

    /// <summary>
    /// A window came to the front: is it something she likes to watch? A game needs Clause 4, a video Clause 3 (the program's
    /// name or the title); that a window fills the whole screen needs neither, it reads nothing.
    /// </summary>
    void MoodForeground(WindowId id)
    {
        if (!MoodOn) return;
        MoodTick();                                  // the time so far belongs to what was in front until now
        _lastUserAct = Seconds();
        _moodFront = "";
        if (id.IsNone) return;
        if (Active is { } c && (c.Allows("games") || c.Allows("windows")))
        {
            var info = _sensor.GetInfo(id);
            if (c.Allows("games") && (_remarks.IsGame(info.Program) || Finds.GameFor(info.Title, info.Program) != null || Games?.IsGame(info) == true)) _moodFront = "game";
            else if (c.Allows("windows") && MoodRules.IsVideo(info.Title, info.Program)) _moodFront = "video";
        }
        if (_moodFront.Length == 0 && _sensor.IsFullscreen(id) && !_sensor.IsShellWindow(id)) _moodFront = "fullscreen";
    }

    string ContextNow()
    {
        if (_moodPretend != null) return _moodPretend;
        if (_moodFront.Length > 0) return _moodFront;
        var now = Seconds();
        if (Active?.Allows("typing") == true && now - _lastKey <= MoodRules.TypingLingerSeconds) return "typing";
        return now - Math.Max(_lastUserAct, _lastKey) >= MoodRules.IdleSeconds ? "idle" : "";
    }

    /// <summary>Brings the numbers up to date by the time that has passed since they were last looked at.</summary>
    void MoodTick()
    {
        if (!MoodOn) return;
        var now = Seconds();
        var minutes = Math.Clamp((now - _moodAt) / 60.0, 0, 180);
        _moodAt = now;
        var r = MoodRules;
        var context = ContextNow();
        MoodContext = context;
        if (context != _stretchOf) { _stretchOf = context; _stretch = 0; _breakLeft = 0; }
        if (!r.Contexts.TryGetValue(context, out var rule)) rule = new MoodRules.Context(0, 0.03, 0, 0);
        var restful = Buffed("rest");                          // soup in her: a sit or a nap gives more
        while (minutes > 1e-6)
        {
            var h = Math.Min(minutes, 0.5);
            minutes -= h;
            var target = rule.Interest;
            if (rule.Patience > 0)
            {
                if (_breakLeft > 0)
                {
                    target = rule.Restless;                     // she has had enough of it for now
                    _breakLeft -= h;
                    if (_breakLeft <= 0) { _breakLeft = 0; _stretch = 0; }
                }
                else if ((_stretch += h) >= rule.Patience) _breakLeft = r.BreakMinutes;
            }
            Interest = target > Interest ? Math.Min(target, Interest + r.InterestRise * h) : Math.Max(target, Interest - r.InterestFall * h);
            Boredom = Math.Clamp(Boredom + (rule.Bore * (1 - Interest) - r.Soothe * Interest) * h, 0, 1);
            var cap = _moodNapping || _moodSitting && Interest >= 0.5 ? MaxEnergy : 1 + ExtraRoom;      // a nap, or chilling out with something to watch, stores extra
            if (Energy < cap)
            {
                var gain = Math.Min(cap - Energy, (_moodNapping ? r.RestNapping * restful : _moodSitting ? r.RestSitting * restful : r.RestStanding) * h);
                Energy += gain;
                if (_moodNapping || _moodSitting) _restGain += gain;
            }
            Naughtiness = Math.Max(0, Naughtiness - r.Calm * h);
        }
    }

    /// <summary>0 = rested enough, 1 = worn out.</summary>
    public double Tiredness => Math.Clamp((MoodRules.TiredBelow - Energy) / MoodRules.TiredBelow, 0, 1);

    /// <summary>The factor her mood puts on a chance or a length (mood.json 'lean'); 1 when there is no rule or the mood is off.</summary>
    public double MoodLean(string kind)
    {
        if (!MoodOn || !MoodRules.Lean.TryGetValue(kind, out var l)) return 1;
        MoodTick();
        var fresh = MoodRules.Reserve > 1 ? Math.Clamp((Energy - 1) / (MoodRules.Reserve - 1), 0, 1) : 0;
        var f = 1 + l.Relaxed * Interest + l.Bored * Boredom + l.Naughty * Naughtiness + l.Fresh * fresh;
        // tiredness that holds her back scales the whole thing down (no amount of boredom gets a worn-out kobold up a window);
        // tiredness that pushes (sitting, longer pauses) is added like the rest
        f = l.Tired < 0 ? f * Math.Max(0, 1 + l.Tired * Tiredness) : f + l.Tired * Tiredness;
        return Math.Clamp(f, l.Floor, Math.Max(l.Floor, l.Top)) * Buffed(kind);          // what she ate, on top
    }

    /// <summary>She did something by her own choice: it costs energy and takes the edge off her boredom.</summary>
    void MoodDid(string kind)
    {
        if (!MoodOn || !MoodRules.Acts.TryGetValue(kind, out var act)) return;
        MoodTick();
        var before = Energy;
        Energy = Math.Max(0, Energy - act.Cost * Buffed("cost"));
        SpendOnAct(kind, act.Cost, before);
        Boredom = Math.Max(0, Boredom - act.Fun);
        Changed?.Invoke();
    }

    void MoodHandled(string kind) => MoodRough(kind);
    void MoodThrown(string kind) { if (kind == "thrown") MoodRough(kind); }

    void MoodRough(string kind)
    {
        _lastUserAct = Seconds();
        if (!MoodOn || !MoodRules.Rough.TryGetValue(kind, out var add)) return;
        MoodTick();
        Naughtiness = Math.Min(1, Naughtiness + add);
        Changed?.Invoke();
    }

    /// <summary>For the debug window: the four numbers and what she takes the user to be doing.</summary>
    public string MoodSummary()
    {
        if (!MoodOn) return "mood: switched off (every chance is as written)";
        MoodTick();
        var what = MoodContext switch { "" => "nothing special", "idle" => "the user is away or still", _ => MoodContext } + (_moodPretend != null ? " (pretended)" : "");
        var patience = MoodRules.Contexts.TryGetValue(MoodContext, out var rule) && rule.Patience > 0
            ? Restless ? $"; restless for another {_breakLeft:0.#} min" : $"; {_stretch:0.#} of {rule.Patience:0} min patience"
            : "";
        return $"mood: interest {Interest:P0}, boredom {Boredom:P0}, energy {Energy:P0}, naughtiness {Naughtiness:P0}{(_moodNapping ? ", napping" : _moodSitting ? ", sitting" : "")}\n"
            + $"she sees: {what}{patience}\n"
            + $"leans: pause x{MoodLean("pause"):0.0}, sit x{MoodLean("sit"):0.0}, nap x{MoodLean("nap"):0.0}, stroll x{MoodLean("stroll"):0.00}, climb x{MoodLean("climb"):0.0}, dig x{MoodLean("dig"):0.0}, mischief x{MoodLean("urge"):0.0}, remarks x{MoodLean("talk"):0.00}\n" + BuffSummary();
    }

    /// <summary>
    /// Debug: "interest", "boredom", "energy", "naughtiness" + a value; "see" + a context ("" = what is really there);
    /// "did" + an act = as if she had just chosen to do that by herself; "minutes" = lets that many minutes pass for her mood; "on" / "off".
    /// </summary>
    public string DebugMood(string what, double value = 0, string context = "")
    {
        switch (what)
        {
            case "on": MoodOn = true; _body.Leaning = MoodLean; _moodAt = Seconds(); break;
            case "off": MoodOn = false; if (_body.Leaning == MoodLean) _body.Leaning = null; break;
            case "see": MoodTick(); _moodPretend = context.Length > 0 ? context : null; break;
            case "did": MoodDid(context); break;
            case "really": MoodTick(); _moodPretend = null; break;
            case "minutes": MoodTick(); _moodAt -= value * 60; break;
            default:
                MoodTick();
                if (what == "interest") Interest = Math.Clamp(value, 0, 1);
                else if (what == "boredom") Boredom = Math.Clamp(value, 0, 1);
                else if (what == "energy") Energy = Math.Clamp(value, 0, MaxEnergy);
                else if (what == "naughtiness") Naughtiness = Math.Clamp(value, 0, 1);
                else return $"no such mood number: {what}";
                break;
        }
        Changed?.Invoke();
        return MoodSummary();
    }
}
