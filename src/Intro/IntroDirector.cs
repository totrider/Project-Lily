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
    public string[] BackDisappointed = Array.Empty<string>(), BackMiffed = Array.Empty<string>(), Resume = Array.Empty<string>(), Landing = Array.Empty<string>();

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
        t.Resume = Strings(d, "resume");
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

    bool _talking, _wasFollowing, _wasWandering;
    /// <summary>Where the crystal hung (screen x): the spot she keeps to while she talks.</summary>
    public int SpotX { get; private set; }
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
        _wasWandering = _body.WanderEnabled;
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
        SpotX = foot.X;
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
        // while she talks she keeps to the ground under the crystal: a few steps to and fro, a sit, never off across the desktop
        _body.StayNear(SpotX);
        _body.SetWandering(_wasWandering);
        RunScript();
    }

    async void RunScript()
    {
        _talking = true;
        _talkStarted = Now();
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

    double _talkStarted;                 // when she started to talk (seconds on her clock)
    double _lineEnds;                  // when the line being said has been on show long enough (seconds on her clock)
    bool _cutOff;                        // she was picked up before the line was done

    static double Now() => Time.GetTicksMsec() / 1000.0;

    /// <summary>
    /// Says one line of her talk. If she is picked up before it has been read, she answers (OnGrabbed), makes her way back to the
    /// crystal's spot (the claw line when it is far) and starts the line again after an "as I was saying", so no part of it is lost.
    /// </summary>
    async Task Speak(string line)
    {
        for (var round = 0; round < 6; round++)
        {
            var seconds = SpeechBubble.ReadTime(line) * Pace;
            _cutOff = false;
            _lineEnds = Now() + seconds;
            _bubble.Say(line, seconds);
            await Wait(seconds + 0.5 * Pace);
            if (!_cutOff || !IsInsideTree()) return;
            await ReturnToSpot();
            if (!IsInsideTree()) return;
            if (_text.Resume.Length > 0)
            {
                var back = Pick(_text.Resume);
                var backSeconds = SpeechBubble.ReadTime(back) * Pace;
                _bubble.Say(back, backSeconds);
                await Wait(backSeconds + 0.3 * Pace);
            }
        }
    }

    /// <summary>Waits until the body is free (put down, landed, not tumbling), then goes back to the crystal's spot and stands there.</summary>
    async Task ReturnToSpot()
    {
        // picked up again on the way: wait for her to be put down and set out once more
        for (var attempt = 0; attempt < 4 && IsInsideTree(); attempt++)
        {
            await ReturnOnce();
            if (IsInsideTree() && _body.State == BodyController.BodyState.Ground && Math.Abs(_body.CentreX - SpotX) <= ArrivedWithin) return;
        }
    }

    async Task ReturnOnce()
    {
        // let the answer to the poke be read and wait for her to be put down and settled
        var limit = Now() + 40 * Pace + 10;
        while (IsInsideTree() && Now() < limit && !(_body.State is BodyController.BodyState.Ground or BodyController.BodyState.Perched && !_body.Tumbling && _body.CanAct))
            await Wait(0.15 * Pace);
        if (!IsInsideTree()) return;
        if (_body.State == BodyController.BodyState.Perched)
        {
            var dropped = new TaskCompletionSource<bool>();
            if (_body.DropDown(ok => dropped.TrySetResult(ok)))
            {
                var guard = GetTree().CreateTimer(8 * Pace + 4);
                guard.Timeout += () => dropped.TrySetResult(false);
                await dropped.Task;
            }
        }
        while (IsInsideTree() && Now() < limit && !(_body.State == BodyController.BodyState.Ground && _body.CanAct)) await Wait(0.15 * Pace);
        if (!IsInsideTree() || Math.Abs(_body.CentreX - SpotX) <= ArrivedWithin) return;
        // far away (another monitor, across the screen): the claw line; otherwise she hurries along the ground
        var arrived = new TaskCompletionSource<bool>();
        Action onGrab = () => arrived.TrySetResult(false);
        _body.Grabbed += onGrab;
        var trip = Math.Abs(_body.CentreX - SpotX);
        var started = trip >= FarTrip && _body.HookSwingTo(SpotX, () => arrived.TrySetResult(true));
        if (!started)
            started = _body.WalkOnGround(SpotX, null, () => arrived.TrySetResult(true), endInSide: false, speed: Math.Max(2f, trip / 200f));
        if (!started) { _body.Grabbed -= onGrab; return; }
        var walkGuard = GetTree().CreateTimer(25 * Pace + 8);
        walkGuard.Timeout += () => arrived.TrySetResult(false);
        await arrived.Task;
        _body.Grabbed -= onGrab;
        // a swing lands roughly: a last step to the spot itself
        if (IsInsideTree() && _body.State == BodyController.BodyState.Ground && _body.CanAct && Math.Abs(_body.CentreX - SpotX) > ArrivedWithin)
        {
            var finish = new TaskCompletionSource<bool>();
            if (_body.WalkOnGround(SpotX, null, () => finish.TrySetResult(true), speed: 2f))
            {
                var g = GetTree().CreateTimer(12 * Pace + 4);
                g.Timeout += () => finish.TrySetResult(false);
                await finish.Task;
            }
        }
    }

    /// <summary>How close to the spot (px) counts as being back at the crystal.</summary>
    public int ArrivedWithin { get; set; } = 90;
    /// <summary>From this far away she takes the claw line back instead of walking.</summary>
    public int FarTrip { get; set; } = 900;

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

    /// <summary>A grab only counts as a poke once she has settled after landing (the click that broke the crystal may still be coming up under her)...</summary>
    public double SettleSeconds { get; set; } = 1.5;
    /// <summary>...and only if she is still held after this long (a stray tap or a click that was not meant for her is let go at once).</summary>
    public double PokeHoldSeconds { get; set; } = 0.3;

    void OnGrabbed()
    {
        if (!_talking || Now() < _talkStarted + SettleSeconds * Pace) return;
        var pickedAt = Now();
        GetTree().CreateTimer(PokeHoldSeconds * Pace).Timeout += () =>
        {
            if (_talking && _body.State == BodyController.BodyState.Carried) Poke(pickedAt);
        };
    }

    void Poke(double pickedAt)
    {
        Pokes++;
        if (pickedAt < _lineEnds) _cutOff = true;        // the line she was saying has to be said again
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
        _body.RoamFreely();                                   // (whoever goes on with the introduction says so in Finished: StayNear(SpotX))
        _body.SetWandering(_wasWandering);
        Finished?.Invoke();
    }

    public override void _ExitTree()
    {
        _body.Grabbed -= OnGrabbed;
        _body.Landed -= OnLanded;
    }
}
