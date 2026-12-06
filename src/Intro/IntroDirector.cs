using System;
using System.Linq;
using System.Threading.Tasks;
using Godot;
using Lily.Behavior;
using Lily.Body;
using Lily.Platform;

namespace Lily.Intro;

/// <summary>The words of the intro, from assets/data/intro.json.</summary>
public sealed class IntroText
{
    public string[] Script = Array.Empty<string>(), Poked = Array.Empty<string>(), Miffed = Array.Empty<string>();
    public string[] BackDisappointed = Array.Empty<string>(), BackMiffed = Array.Empty<string>(), Landing = Array.Empty<string>();

    static string[] Strings(Godot.Collections.Dictionary d, string key) =>
        d.ContainsKey(key) ? d[key].AsGodotArray().Select(v => v.AsString()).ToArray() : Array.Empty<string>();

    public static IntroText Load(string path = "res://assets/data/intro.json")
    {
        var t = new IntroText();
        if (!FileAccess.FileExists(path)) return t;
        var d = Json.ParseString(FileAccess.GetFileAsString(path)).AsGodotDictionary();
        t.Script = Strings(d, "script");
        t.Poked = Strings(d, "poked");
        t.Miffed = Strings(d, "miffed");
        t.BackDisappointed = Strings(d, "back_disappointed");
        t.BackMiffed = Strings(d, "back_miffed");
        t.Landing = Strings(d, "landing");
        return t;
    }
}

/// <summary>
/// The first-run intro: a crystal comes out of a portal and waits to be clicked; the third click shatters it and Lily steps out,
/// greets the user, asks whether she may stay, promises to behave and lists what she can do. Poking (picking her up) while she talks
/// makes her miffed. If the program is closed before the intro is finished, that is remembered (<c>early_closes</c>) and the next
/// start opens with disappointment, then miffedness. When it is over the contract follows (the app listens to <see cref="Finished"/>).
/// What she says is data; what survives between runs is a few values in a settings file.
/// </summary>
public partial class IntroDirector : Node
{
    public const string DefaultSettings = "user://settings.cfg";

    readonly Window _lily;
    readonly long _lilyHandle;
    readonly IDesktopSensor _sensor;
    readonly BodyController _body;
    readonly BodySprite _sprite;
    readonly SpeechBubble _bubble;
    readonly Func<Rect2I> _usable;
    readonly IntroText _text;
    readonly string _settings;
    readonly bool _preview;
    readonly RandomNumberGenerator _rng = new();

    bool _talking, _wasFollowing;
    double _extra;                       // seconds added to the current wait (an interruption was answered)
    int _closes;                         // how many earlier runs were closed before the intro was finished

    public CrystalWindow? Crystal { get; private set; }
    /// <summary>How many times she was picked up while talking.</summary>
    public int Pokes { get; private set; }
    public bool Done { get; private set; }
    /// <summary>Scales how long each line stays (the quiet test shortens it).</summary>
    public double Pace { get; set; } = 1;
    public event Action? Finished;

    /// <param name="preview">Show it without keeping count: nothing is written to the settings file.</param>
    public IntroDirector(Window lily, long lilyHandle, IDesktopSensor sensor, BodyController body, BodySprite sprite, SpeechBubble bubble,
        Func<Rect2I> usable, IntroText text, string settingsPath = DefaultSettings, bool preview = false)
    {
        _lily = lily; _lilyHandle = lilyHandle; _sensor = sensor; _body = body; _sprite = sprite; _bubble = bubble;
        _usable = usable; _text = text; _settings = settingsPath; _preview = preview;
    }

    /// <summary>True if the intro has never been finished (first run).</summary>
    public static bool IsNeeded(string settingsPath = DefaultSettings)
    {
        var cfg = new ConfigFile();
        cfg.Load(settingsPath);
        return !(bool)cfg.GetValue("intro", "done", false);
    }

    void Remember(Action<ConfigFile> change)
    {
        if (_preview) return;
        var cfg = new ConfigFile();
        cfg.Load(_settings);
        change(cfg);
        cfg.Save(_settings);
    }

    public void Start()
    {
        _rng.Randomize();
        var cfg = new ConfigFile();
        cfg.Load(_settings);
        _closes = (int)cfg.GetValue("intro", "early_closes", 0);
        if (!_preview && (bool)cfg.GetValue("intro", "in_progress", false)) _closes++;       // the last run was closed in the middle of it
        Remember(c => { c.SetValue("intro", "early_closes", _closes); c.SetValue("intro", "in_progress", true); });

        // she rests in the crystal: nothing of her is on the screen, and she does not wander or hop onto windows until she is out
        _wasFollowing = _body.FollowActiveWindows;
        _body.Sleep();
        _sprite.Pause();
        _sensor.SetOverlayVisible(_lilyHandle, false);
        _body.SetWandering(false);
        _body.FollowActiveWindows = false;

        Crystal = new CrystalWindow(CrystalTint.FromWallpaper(_sensor.GetWallpaperPath())) { Raise = h => _sensor.RaiseOverlay(h) };
        AddChild(Crystal);
        Crystal.Place(_usable());
        Crystal.Shattered += OnShattered;
        _sensor.ConfigureOverlayWindow(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, Crystal.GetWindowId()));
        Crystal.Appear();
    }

    void OnShattered()
    {
        // she drops out of the crystal in the middle of the screen and falls to the bottom of it
        var foot = Crystal!.FootPoint;
        _sensor.SetOverlayVisible(_lilyHandle, true);
        _sprite.Resume();
        _body.Wake();
        _lily.Position = new Vector2I(foot.X - _lily.Size.X / 2, foot.Y - BodySprite.FeetY);
        _body.Grabbed += OnGrabbed;
        _body.Landed += OnLanded;
        _body.Fall();
        _fallGuard = GetTree().CreateTimer(12 * Pace + 8);                       // if she is picked up and put on a window instead, do not wait for ever
        _fallGuard.Timeout += OnLanded;
    }

    SceneTreeTimer? _fallGuard;
    bool _landed;

    void OnLanded()
    {
        if (_landed) return;
        _landed = true;
        _body.Landed -= OnLanded;
        RunScript();
    }

    async void RunScript()
    {
        _talking = true;
        Face("intro_landing");
        if (_text.Landing.Length > 0) await Speak(Pick(_text.Landing));
        if (_closes == 1 && _text.BackDisappointed.Length > 0) await Speak(Pick(_text.BackDisappointed));
        else if (_closes >= 2 && _text.BackMiffed.Length > 0) await Speak(Pick(_text.BackMiffed));
        foreach (var line in _text.Script)
        {
            if (!IsInsideTree()) return;
            await Speak(line);
        }
        Finish();
    }

    /// <summary>Which face goes with which moment of the intro (the same file the rest of her uses).</summary>
    public Lily.Behavior.FaceMoments Faces { get; set; } = Lily.Behavior.FaceMoments.Load();

    void Face(string moment)
    {
        if (Faces.Pick(moment, "", _rng) is { } pick) _sprite.SetFace(pick.Face, (float)(pick.Seconds * Pace));
    }

    string Pick(string[] lines) => lines[_rng.RandiRange(0, lines.Length - 1)];

    async Task Speak(string line)
    {
        var seconds = (1.8 + line.Length * 0.05) * Pace;
        _bubble.Say(line, seconds);
        await Wait(seconds + 0.5 * Pace);
    }

    /// <summary>Waits, plus any time an interruption added meanwhile.</summary>
    async Task Wait(double seconds)
    {
        await ToSignal(GetTree().CreateTimer(seconds), SceneTreeTimer.SignalName.Timeout);
        while (_extra > 0)
        {
            var more = _extra;
            _extra = 0;
            await ToSignal(GetTree().CreateTimer(more), SceneTreeTimer.SignalName.Timeout);
        }
    }

    void OnGrabbed()
    {
        if (!_talking) return;
        Pokes++;
        var group = Pokes >= 3 ? _text.Miffed : _text.Poked;
        Face(Pokes >= 3 ? "intro_miffed" : "intro_poked");
        if (group.Length == 0) return;
        var seconds = 2.5 * Pace;
        _bubble.Say(Pick(group), seconds);
        _extra += seconds;
    }

    void Finish()
    {
        _talking = false;
        _body.Grabbed -= OnGrabbed;
        Done = true;
        Remember(c => { c.SetValue("intro", "done", true); c.SetValue("intro", "in_progress", false); c.SetValue("intro", "early_closes", 0); });
        _body.FollowActiveWindows = _wasFollowing;
        _body.SetWandering(true);
        Finished?.Invoke();
    }

    public override void _ExitTree()
    {
        _body.Grabbed -= OnGrabbed;
        _body.Landed -= OnLanded;
    }
}
