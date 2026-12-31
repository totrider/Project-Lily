using System;
using Godot;

namespace Lily.Behavior;

/// <summary>
/// A speech bubble: a small transparent, click-through window of its own that floats above Lily's head while she talks,
/// then fades. It goes where she goes, and lets go of her when she moves too fast to read it; see <see cref="LetGoSpeed"/>.
/// </summary>
public partial class SpeechBubble : Window
{
    // All of these follow her size (a smaller screen gets a smaller her and a smaller bubble).
    static int Sized(int px) => Math.Max(1, Mathf.RoundToInt(px * Lily.Body.BodySprite.UiFactor));
    static int FontSize => Math.Max(11, Sized(18));
    static int MaxTextWidth => Sized(260);
    static int Pad => Sized(12);
    static int Tail => Sized(12);
    static int TailInset => Sized(14);       // the tail's tip keeps this far from the bubble's corners

    readonly Window _lily;
    readonly Func<Rect2I> _usable;
    readonly Control _box;
    Vector2I _headOffset;
    string _text = "";
    Tween? _tween;
    bool _closing;

    /// <summary>What the bubble is saying now (empty when it is not showing), for tests.</summary>
    public string Text => _text;
    public bool Showing => Visible && !_closing;
    /// <summary>The bubble's bottom edge (the tip of its tail), desktop y, for tests.</summary>
    public int BottomY => Position.Y + Size.Y;

    /// <summary>Raises the window above other always-on-top windows (set by the app).</summary>
    public Action<long>? Raise { get; set; }

    /// <param name="headOffset">Where the top of her head is, as an offset from her window's top-left corner.</param>
    public SpeechBubble(Window lily, Vector2I headOffset, Func<Rect2I> usable)
    {
        _lily = lily;
        _headOffset = headOffset;
        _usable = usable;
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unfocusable = true;
        MousePassthrough = true;
        Lily.Platform.OverlayWindow.NeverCatchClicks(this);
        _box = new Control { MouseFilter = Control.MouseFilterEnum.Ignore, Modulate = new Color(1, 1, 1, 0) };
        _box.SetAnchorsPreset(Control.LayoutPreset.FullRect);
        _box.Draw += DrawBubble;
        AddChild(_box);
        SetProcess(false);
    }

    static Vector2 Measure(string text) =>
        ThemeDB.FallbackFont.GetMultilineStringSize(text, HorizontalAlignment.Left, MaxTextWidth, FontSize);

    /// <summary>The tallest a line may make the bubble when it quotes something of unknown length.</summary>
    public const int MostLines = 4;

    /// <summary>Would the whole of this line make a bubble of an ordinary size? Nothing is ever cut to make it fit.</summary>
    public bool Fits(string text) => Measure(Fill != null ? Fill(text) : text).Y <= ThemeDB.FallbackFont.GetHeight(FontSize) * (MostLines + 0.5f);

    int _lift;
    float? _aside;              // this line stands beside her: its middle's distance from the anchor (null: above her)

    /// <summary>Where the top of her head is now, as an offset from her window's corner (a tall hat raises it): asked for every new line.</summary>
    public Func<Vector2I>? Head { get; set; }

    /// <summary>
    /// The place on the desktop of the thing she is showing, or null. The bubble never covers it: it goes above it, and where the
    /// screen has no room for that, beside her.
    /// </summary>
    public Func<Rect2I?>? KeepClear { get; set; }

    /// <summary>The bubble stands beside her because there is no room above, for tests.</summary>
    public bool Aside => _aside != null;

    /// <summary>Fills in the name tokens of a line ({you}, {others}, ...) before it is shown: every line she says passes here.</summary>
    public Func<string, string>? Fill { get; set; }

    /// <summary>
    /// How long a line needs to be read, in seconds: a moment to notice it, then its length, and a little more per letter for a
    /// long one. No line shows for less (unless the next one takes its place); whoever times something to a line asks here.
    /// </summary>
    public static double ReadTime(string text) => text.Length == 0 ? 0 : 2.0 + text.Length * 0.07 + Math.Max(0, text.Length - 60) * 0.02;

    sealed record Line(string Text, double? Seconds, int Lift, Func<bool>? Ready);
    Line? _waiting;
    Tween? _patience, _retry;

    /// <summary>A line is waiting for the one on show to be read.</summary>
    public bool HasWaiting => _waiting != null;

    /// <summary>
    /// Says a line without cutting off another: at once when nothing is showing, else when the line on show has had its time.
    /// Only one line waits (a newer one takes its place), and after <paramref name="patience"/> seconds it is stale and dropped.
    /// <paramref name="ready"/>: asked before it is said; false = not a good moment, it goes on waiting.
    /// </summary>
    public void SayWhenFree(string text, double? seconds = null, int lift = 0, double patience = 12, Func<bool>? ready = null)
    {
        _waiting = new Line(text, seconds, lift, ready);
        _patience?.Kill();
        _patience = CreateTween();
        _patience.TweenInterval(patience);
        _patience.TweenCallback(Callable.From(DropWaiting));
        SayWaiting();
    }

    void DropWaiting()
    {
        _waiting = null;
        _patience?.Kill();
        _retry?.Kill();
    }

    /// <summary>The waiting line's turn, if nothing is showing (it is asked again when the line on show ends).</summary>
    void SayWaiting()
    {
        _retry?.Kill();
        if (_waiting is not { } line || Showing) return;
        if (line.Ready?.Invoke() == false)
        {
            _retry = CreateTween();
            _retry.TweenInterval(0.5);
            _retry.TweenCallback(Callable.From(SayWaiting));
            return;
        }
        DropWaiting();
        Say(line.Text, line.Seconds, line.Lift);
    }

    /// <summary>
    /// Says <paramref name="text"/> now, in place of whatever is showing, for at least its <see cref="ReadTime"/>. <paramref name="lift"/> raises the bubble by that many
    /// pixels for this line: she is holding something up over her head and the bubble goes above it.
    /// </summary>
    public void Say(string text, double? seconds = null, int lift = 0)
    {
        if (Fill != null) text = Fill(text);
        _lift = lift;
        _text = text;
        _closing = false;
        var m = Measure(text);
        Size = new Vector2I(Mathf.CeilToInt(m.X) + Pad * 2, Mathf.CeilToInt(m.Y) + Pad * 2 + Tail);
        Follow();
        _tween?.Kill();
        _box.QueueRedraw();
        Visible = true;
        SetProcess(true);
        Raise?.Invoke(DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, GetWindowId()));
        _tween = CreateTween();
        _tween.TweenProperty(_box, "modulate:a", 1f, 0.15);
        _tween.TweenInterval(Math.Max(seconds ?? 0, ReadTime(text)));
        _tween.TweenCallback(Callable.From(FadeOut));
    }

    /// <summary>Fades the bubble out now; a line that was waiting is dropped.</summary>
    public void Fade()
    {
        DropWaiting();
        FadeOut();
    }

    void FadeOut()
    {
        if (!Visible || _closing) return;
        _closing = true;
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenProperty(_box, "modulate:a", 0f, 0.25);
        _tween.TweenCallback(Callable.From(() => { Visible = false; _closing = false; SetProcess(false); _text = ""; _fx?.Kill(); SayWaiting(); }));
    }

    /// <summary>
    /// A new line is attached to her: the bubble goes where she goes (walking, strolling, small moves). When she moves faster than
    /// this, in pixels per second (thrown, falling, on the claw line, yanked about), it lets go of her: text that copies that cannot
    /// be read. From then on the bubble stays where it is until it fades; only the next line is attached again.
    /// </summary>
    public float LetGoSpeed { get; set; } = 400;
    /// <summary>Her speed is averaged over about this long, so that one small jump of her window is not taken for speed.</summary>
    public float SpeedSmoothing { get; set; } = 0.06f;
    /// <summary>
    /// Letting go is not a dead stop: the bubble slides on the way she went and comes to rest. It starts at her speed, at most
    /// <see cref="SlideMaxSpeed"/>, and loses it within about <see cref="SlideSeconds"/> (it travels speed x seconds: 45 px at most).
    /// </summary>
    public float SlideMaxSpeed { get; set; } = 450;
    public float SlideSeconds { get; set; } = 0.1f;
    /// <summary>
    /// Once it has let go: how far she may be from the bubble's spot, in pixels (sideways, upward, downward), and still be "at" it,
    /// so that its tail points at her. Further away the tail slides into the box and the bubble is a caption on its own.
    /// </summary>
    public int HoldSide { get; set; } = 150;
    public int HoldUp { get; set; } = 60;
    public int HoldDown { get; set; } = 110;
    /// <summary>She has to come this much inside the zone again before the tail comes back out (no flicker at the border).</summary>
    public int ReachBack { get; set; } = 15;
    /// <summary>How long the tail takes to slide into the box, and to come out again, in seconds.</summary>
    public double TailInSeconds { get; set; } = 0.45;
    public double TailOutSeconds { get; set; } = 0.2;
    /// <summary>
    /// While somebody holds her: the point she is held at (the pointer), else null. The bubble then belongs to that point and not to
    /// her head, because she swings and spins around it while the eyes of whoever holds her are on the pointer.
    /// </summary>
    public Func<Vector2I?>? Holder { get; set; }
    /// <summary>How far above the holding point the bubble's tail ends.</summary>
    public int HolderGap { get; set; } = 24;

    Vector2 _anchor;            // the point the bubble hangs over: her head while attached, a fixed spot once it has let go
    bool _attached = true;
    Vector2 _last;              // where she was a frame ago, and her smoothed speed (only kept while attached)
    Vector2 _speed;
    Rect2I _area;               // the screen area the bubble is kept inside
    Vector2 _slide;             // what is left of the slide after letting go, px/s
    float _tipX = -1;           // where the tail's tip is, in the bubble (it leans toward her)
    float _tail = 1;            // how far the tail is out, 0..1
    bool _tailOut = true;
    Tween? _fx;

    /// <summary>The point the bubble hangs over now, for tests.</summary>
    public Vector2 Anchor => _anchor;
    /// <summary>The bubble still goes where she goes (false: it has let go and stays where it is), for tests.</summary>
    public bool Attached => _attached;
    /// <summary>The tail is out and points at her (false: she has left, the bubble is a caption on its own), for tests.</summary>
    public bool TailOut => _tailOut;
    /// <summary>What the bubble belongs to: the top of her head, or the point she is held at.</summary>
    Vector2 Target => Holder?.Invoke() is { } held ? held - new Vector2(0, HolderGap * Lily.Body.BodySprite.UiFactor) : _lily.Position + _headOffset;

    public override void _Process(double delta)
    {
        var target = Target;
        if (_attached)
        {
            if (delta > 0)
            {
                var now = (target - _last) / (float)delta;
                _speed += (now - _speed) * (1 - Mathf.Exp(-(float)delta / SpeedSmoothing));
            }
            _last = target;
            if (_speed.Length() > LetGoSpeed)
            {
                _attached = false;                      // the bubble stays where it was a frame ago, and slides on a little
                _slide = _speed.LimitLength(SlideMaxSpeed);
            }
            else _anchor = target;
        }
        if (!_attached)
        {
            if (_slide != Vector2.Zero)
            {
                _anchor += _slide * (float)delta;
                _slide *= Mathf.Exp(-(float)delta / SlideSeconds);
                if (_slide.Length() < 8) _slide = Vector2.Zero;
            }
            var d = target - _anchor;
            var k = Lily.Body.BodySprite.UiFactor;
            var margin = _tailOut ? 0 : ReachBack * k;
            var near = Math.Abs(d.X) <= HoldSide * k - margin && d.Y >= -(HoldUp * k - margin) && d.Y <= HoldDown * k - margin;
            if (_aside == null && near != _tailOut) ShowTail(near);
        }
        Place();
    }

    /// <summary>Puts the bubble straight over her head, attached to her, tail out (a new line starts like that).</summary>
    void Follow()
    {
        _fx?.Kill();
        _aside = null;
        if (Head != null) _headOffset = Head();
        _tailOut = true;
        _tail = 1;
        _attached = true;
        _speed = _slide = Vector2.Zero;
        _anchor = _last = Target;
        Place();
    }

    /// <summary>The tail slides out of the bubble or back into it.</summary>
    void ShowTail(bool show)
    {
        _tailOut = show;
        _fx?.Kill();
        _fx = CreateTween();
        _fx.TweenMethod(Callable.From<float>(SetTail), _tail, show ? 1f : 0f, show ? TailOutSeconds : TailInSeconds)
            .SetTrans(Tween.TransitionType.Sine).SetEase(show ? Tween.EaseType.Out : Tween.EaseType.InOut);
    }

    void SetTail(float out01)
    {
        _tail = out01;
        _box.QueueRedraw();
    }

    /// <summary>Bottom centre of the bubble sits just above the anchor; it stays inside the usable screen, and its tail leans toward her.</summary>
    void Place()
    {
        // The screen to stay on is hers only while the bubble is attached to her. Once it has let go it keeps the screen it was on:
        // flung over to another monitor, she would otherwise pull the bubble across with her.
        if (_attached) _area = _usable();
        var pos = Spot();
        if (_attached && _aside == null && KeepClear?.Invoke() is { } thing && new Rect2I(pos, Size).Intersects(thing))
        {
            StepClear(pos, thing);
            pos = Spot();
        }
        if (Position != pos) Position = pos;
        if (!_tailOut) return;              // (a tail on its way in keeps its lean)
        var tipX = Math.Clamp(Target.X - pos.X, Math.Min(TailInset, Size.X / 2f), Math.Max(Size.X - TailInset, Size.X / 2f));
        if (tipX != _tipX)
        {
            _tipX = tipX;
            _box.QueueRedraw();
        }
    }

    /// <summary>Where the bubble belongs: over the anchor (or beside it), inside the screen.</summary>
    Vector2I Spot()
    {
        var pos = new Vector2I(Mathf.RoundToInt(_anchor.X + (_aside ?? 0)) - Size.X / 2, Mathf.RoundToInt(_anchor.Y) - Size.Y - 2 - _lift);
        pos.X = Math.Clamp(pos.X, _area.Position.X, Math.Max(_area.Position.X, _area.End.X - Size.X));
        if (pos.Y < _area.Position.Y) pos.Y = _area.Position.Y;
        return pos;
    }

    /// <summary>
    /// The bubble would cover the thing she shows: it goes higher, or, when the top of the screen is in the way (the longer the
    /// line, the further down it would reach), beside her and the thing. It stays there for the rest of the line.
    /// </summary>
    void StepClear(Vector2I pos, Rect2I thing)
    {
        var up = pos.Y + Size.Y - (thing.Position.Y - Sized(4));
        if (pos.Y - up >= _area.Position.Y)
        {
            _lift += up;
            return;
        }
        var left = Math.Min(thing.Position.X, _anchor.X - Sized(HeadHalf)) - Sized(8);
        var right = Math.Max(thing.End.X, _anchor.X + Sized(HeadHalf)) + Sized(8);
        var roomLeft = left - _area.Position.X;
        var roomRight = _area.End.X - right;
        // on the side away from the thing when it fits there, else where there is more room
        var goRight = thing.GetCenter().X <= _anchor.X;
        if ((goRight ? roomRight : roomLeft) < Size.X) goRight = roomRight > roomLeft;
        _aside = (goRight ? right + Size.X / 2f : left - Size.X / 2f) - _anchor.X;
        _fx?.Kill();
        _tailOut = false;                   // (a tail pointing down beside her would point at nothing)
        _tail = 0;
        _box.QueueRedraw();
    }

    /// <summary>Half the width of her head with its horns, about, at her full size.</summary>
    const int HeadHalf = 70;

    void DrawBubble()
    {
        var w = Size.X;
        var h = Size.Y - Tail;
        var fill = new Color(0.98f, 0.93f, 0.78f);
        var ink = new Color(0.16f, 0.12f, 0.17f);
        var style = new StyleBoxFlat
        {
            BgColor = fill, BorderColor = ink,
            CornerRadiusTopLeft = 8, CornerRadiusTopRight = 8, CornerRadiusBottomLeft = 8, CornerRadiusBottomRight = 8,
        };
        style.SetBorderWidthAll(2);
        _box.DrawStyleBox(style, new Rect2(1, 1, w - 2, h - 2));
        if (_tail >= 0.05f)                                         // (tucked in: a plain box)
        {
            var lean = _tipX < 0 ? w / 2f : _tipX;                  // the tip points at her head,
            var cx = Math.Clamp(lean, Math.Min(TailInset + 6, w / 2f), Math.Max(w - TailInset - 6, w / 2f));   // the root stays on the flat part of the edge
            var tip = new Vector2(cx, h - 2).Lerp(new Vector2(lean, h + Tail - 1), _tail);
            var tail = new[] { new Vector2(cx - 8, h - 2), tip, new Vector2(cx + 8, h - 2) };
            _box.DrawColoredPolygon(tail, fill);
            _box.DrawPolyline(tail, ink, 2f, true);
            _box.DrawLine(new Vector2(cx - 7, h - 2), new Vector2(cx + 7, h - 2), fill, 3f);
        }
        _box.DrawMultilineString(ThemeDB.FallbackFont, new Vector2(Pad, Pad + FontSize - 3), _text, HorizontalAlignment.Left, MaxTextWidth, FontSize, -1, ink);
    }
}
