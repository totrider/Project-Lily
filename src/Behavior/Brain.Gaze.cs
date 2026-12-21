using System;
using Godot;

namespace Lily.Behavior;

// Mostly she looks out of the screen, at the person in front of it. Her eyes go to the pointer only while it has her
// attention: for a while after she was handled (picked up and put down), and now and then as a glance when its movement
// catches her eye. While it has, her eyes follow it: one of eight directions (the art's look_* eyes), changed only when the
// pointer crosses into another direction as seen from her eyes. The system reports pointer moves as events; nothing is polled.
// A pointer that has been still for a while is no longer interesting. Needs no contract: it is the pointer near her own spot,
// nothing about what is on the screen. A face of a moment always wins over the gaze (BodySprite).
public partial class Brain
{
    /// <summary>Whether her eyes follow the pointer.</summary>
    public bool GazeFollows
    {
        get => _gazeFollows;
        set { _gazeFollows = value; if (!value) GazeLetGo(); }
    }
    bool _gazeFollows = true;

    /// <summary>Seconds the pointer must be still before she looks ahead again.</summary>
    public double GazeRestSeconds { get; set; } = 4;
    /// <summary>Closer to her eyes than this (pixels) she looks straight ahead: the pointer is on her face.</summary>
    public float GazeNear { get; set; } = 60;
    /// <summary>Degrees past the border between two directions before her eyes move on (stops flicker on a border).</summary>
    public float GazeSlack { get; set; } = 8;

    /// <summary>Seconds the pointer keeps her attention after she was handled.</summary>
    public (double Min, double Max) GazeAfterTouchSeconds { get; set; } = (20, 40);
    /// <summary>Seconds between the moments a moving pointer can catch her eye by itself.</summary>
    public (double Min, double Max) GazeGlanceEvery { get; set; } = (25, 90);
    /// <summary>Seconds such a glance lasts.</summary>
    public (double Min, double Max) GazeGlanceSeconds { get; set; } = (2, 6);

    /// <summary>True while the pointer has her attention (her eyes follow it).</summary>
    public bool GazeAttentive => _gazeAttention is { } t && !t.IsStopped();

    Timer? _gazeRest, _gazeAttention, _gazeGlance;
    bool _glanceReady;                 // the next pointer move catches her eye

    static readonly string[] GazeNames = { "r", "ur", "u", "ul", "l", "dl", "d", "dr" };      // every 45 degrees, anticlockwise from the right

    void InitGaze()
    {
        _gazeRest = new Timer { OneShot = true };
        AddChild(_gazeRest);
        _gazeRest.Timeout += () => _body.LookAt("");
        _gazeAttention = new Timer { OneShot = true };
        AddChild(_gazeAttention);
        _gazeAttention.Timeout += GazeLetGo;
        _gazeGlance = new Timer { OneShot = true };
        AddChild(_gazeGlance);
        _gazeGlance.Timeout += () => _glanceReady = true;      // (nothing happens until the pointer next moves)
        ScheduleGlance();
        _sensor.PointerMoved += OnPointerMoved;
    }

    void ExitGaze() => _sensor.PointerMoved -= OnPointerMoved;

    void ScheduleGlance()
    {
        _glanceReady = false;
        _gazeGlance?.Start(_rng.RandfRange((float)GazeGlanceEvery.Min, (float)GazeGlanceEvery.Max));
    }

    /// <summary>The pointer has her attention for this long (at least: a longer one already running is kept).</summary>
    public void GazeAttend(double seconds)
    {
        if (!_gazeFollows || _gazeAttention == null || seconds <= 0) return;
        if (_gazeAttention.IsStopped() || _gazeAttention.TimeLeft < seconds) _gazeAttention.Start(seconds);
    }

    /// <summary>She was handled: the pointer is the hand that did it, so she watches it for a while.</summary>
    void GazeAfterTouch() => GazeAttend(_rng.RandfRange((float)GazeAfterTouchSeconds.Min, (float)GazeAfterTouchSeconds.Max));

    /// <summary>Her eyes leave the pointer and go back to the person in front of the screen.</summary>
    void GazeLetGo()
    {
        _gazeAttention?.Stop();
        _gazeRest?.Stop();
        _body.LookAt("");
        ScheduleGlance();
    }

    /// <summary>Debug: a glance at the pointer now.</summary>
    public string DebugGlance()
    {
        if (!_gazeFollows) return "her eyes are switched off (tick 'Her eyes may go to the pointer')";
        var seconds = _rng.RandfRange((float)GazeGlanceSeconds.Min, (float)GazeGlanceSeconds.Max);
        GazeAttend(seconds);
        OnPointerMoved();
        return $"she glances at the pointer for {seconds:0.0} s (looking: {(_body.Gaze == "" ? "straight ahead, it is on her face" : _body.Gaze)})";
    }

    /// <summary>The wait for the next glance ran out (the self-test calls this instead of waiting).</summary>
    public void TriggerGlanceForTest() => _glanceReady = true;

    void OnPointerMoved()
    {
        if (!_gazeFollows || _body.Asleep) return;
        if (!GazeAttentive)
        {
            if (!_glanceReady) return;                         // not interested: she keeps looking out of the screen
            _glanceReady = false;
            GazeAttend(_rng.RandfRange((float)GazeGlanceSeconds.Min, (float)GazeGlanceSeconds.Max));
        }
        var now = _body.Gaze;
        var to = GazeToward(_body.Pointer() - _body.EyePoint, now);
        if (to != now) _body.LookAt(to);
        if (to != "") _gazeRest!.Start(GazeRestSeconds);       // (restarts on every move: it only fires once the pointer rests)
        else _gazeRest!.Stop();
    }

    /// <summary>The direction to look in for a pointer at <paramref name="d"/> from her eyes (screen pixels, y down), given
    /// where she looks <paramref name="now"/>: "" = straight ahead.</summary>
    public string GazeToward(Vector2 d, string now)
    {
        var far = d.Length();
        if (far < (now == "" ? GazeNear * Lily.Body.BodySprite.UiFactor * 1.3f : GazeNear * Lily.Body.BodySprite.UiFactor)) return "";
        var angle = Mathf.RadToDeg(Mathf.Atan2(-d.Y, d.X));                        // 0 = right, 90 = up
        var at = Array.IndexOf(GazeNames, now);
        if (at >= 0 && Math.Abs(Mathf.Wrap(angle - at * 45f, -180f, 180f)) <= 22.5f + GazeSlack) return now;
        return GazeNames[Mathf.PosMod(Mathf.RoundToInt(angle / 45f), 8)];
    }
}
