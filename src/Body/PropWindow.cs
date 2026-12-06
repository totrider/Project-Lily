using System;
using Godot;

namespace Lily.Body;

/// <summary>
/// A thing she has thrown, outside her own window: it flies on an arc, bounces on the ground and off the sides of its box, comes
/// to rest, lies there, and is later drawn into her pouch. One click-through window, following the window region rule the same
/// way as <see cref="HookWindow"/>: shown once, tiny, and never hidden again; held (a tiny triangle) while unused and while it is
/// moved or resized; drawn empty a few frames after that; and only a small box around the thing is ever let through.
/// Frame callback only while the thing is in the air.
/// </summary>
public partial class PropWindow : Window
{
    static readonly Vector2[] HeldRegion = { new(0, 0), new(2, 0), new(0, 2) };
    static readonly Vector2I IdleSize = new(8, 8);
    const int DrawnFrames = 3;
    const float Lead = 40f;                 // room around the thing for a frame of flight

    readonly Painter _painter;
    readonly int _art;
    int _generation;
    Vector2 _pos, _vel;                     // the thing's middle, desktop pixels
    float _spin, _groundY, _half;
    int _bounces;
    Action<Vector2>? _rested;
    Tween? _tween;

    /// <summary>Gravity (px/s²), how much speed a bounce keeps, and how much sideways speed the ground leaves.</summary>
    public float Gravity { get; set; } = 2200f;
    public float Bounce { get; set; } = 0.45f;
    public float Friction { get; set; } = 0.7f;

    public PropWindow(int artScale)
    {
        _art = artScale;
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unfocusable = true;
        MousePassthrough = true;
        Size = IdleSize;
        _painter = new Painter { TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Blank = true };
        AddChild(_painter);
        SetProcess(false);
    }

    /// <summary>Call once, after adding it to the tree: the window is shown (tiny, held) and stays shown for good.</summary>
    public void Open(Vector2I at)
    {
        Position = at;
        Size = IdleSize;
        Visible = true;
        Hold();
    }

    /// <summary>True from <see cref="Begin"/> to <see cref="End"/>.</summary>
    public bool Active { get; private set; }
    /// <summary>True once the window has drawn itself empty at its new place and lets the thing through.</summary>
    public bool Ready { get; private set; }
    public bool Flying { get; private set; }
    /// <summary>True while the thing lies still on the ground.</summary>
    public bool Resting { get; private set; }
    /// <summary>The thing's middle (desktop pixels) and how often it has touched the ground.</summary>
    public Vector2 Thing => _pos;
    public int Bounces => _bounces;

    void Hold() => DisplayServer.WindowSetMousePassthrough(HeldRegion, GetWindowId());

    /// <summary>
    /// Puts the window over <paramref name="box"/> (desktop pixels): the whole flight must lie inside it (the thing bounces off its
    /// sides). The thing shows only a few drawn frames later, so call this when she winds up, not when she lets go.
    /// </summary>
    public async void Begin(Rect2I box)
    {
        var generation = ++_generation;
        _tween?.Kill();
        Active = true;
        Ready = false;
        Flying = false;
        Resting = false;
        SetProcess(false);
        Hold();
        _painter.Blank = true;
        _painter.QueueRedraw();
        Position = box.Position;
        Size = box.Size;
        for (var i = 0; i < DrawnFrames; i++)
        {
            await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
            if (generation != _generation || !IsInsideTree()) return;
        }
        Ready = true;
        ApplyRegion();
    }

    /// <summary>
    /// The thing leaves her hand: its middle at <paramref name="from"/> (desktop pixels) with <paramref name="velocity"/> (px/s); the
    /// ground is at <paramref name="groundY"/>. <paramref name="rested"/> gets where it came to rest.
    /// </summary>
    public void Throw(Texture2D picture, Vector2 from, Vector2 velocity, float groundY, Action<Vector2> rested)
    {
        if (!Active) return;
        _painter.Picture = picture;
        _painter.Zoom = _art;
        _painter.Alpha = 1f;
        _painter.Turn = 0f;
        _half = picture.GetHeight() * _art / 2f;
        _pos = from;
        _vel = velocity;
        _spin = Mathf.Sign(velocity.X) * 9f;
        _groundY = groundY;
        _bounces = 0;
        _rested = rested;
        Flying = true;
        Resting = false;
        Show(false);
        SetProcess(true);
    }

    public override void _Process(double delta)
    {
        if (!Flying) { SetProcess(false); return; }
        var dt = (float)Math.Clamp(delta, 0.001, 0.05);
        _vel.Y += Gravity * dt;
        _pos += _vel * dt;
        _painter.Turn += _spin * dt;
        float left = Position.X + _half + 4, right = Position.X + Size.X - _half - 4;
        if (_pos.X < left) { _pos.X = left; _vel.X = Math.Abs(_vel.X) * Bounce; _spin = -_spin; }
        else if (_pos.X > right) { _pos.X = right; _vel.X = -Math.Abs(_vel.X) * Bounce; _spin = -_spin; }
        var floor = _groundY - _half;
        if (_pos.Y >= floor && _vel.Y > 0)
        {
            _pos.Y = floor;
            _bounces++;
            _vel = new Vector2(_vel.X * Friction, -_vel.Y * Bounce);
            _spin *= 0.5f;
            if (Math.Abs(_vel.Y) < 140f || _bounces >= 6)
            {
                Flying = false;
                Resting = true;
                SetProcess(false);
                _painter.Turn = 0f;                                      // it settles the right way up
                Show(false);
                var cb = _rested;
                _rested = null;
                cb?.Invoke(_pos);
                return;
            }
        }
        Show(false);
    }

    /// <summary>The thing lying on the ground is drawn in to <paramref name="to"/> (desktop pixels, her pouch) and shrinks away; then <paramref name="done"/>.</summary>
    public void PickUp(Vector2 to, double seconds, Action done)
    {
        if (!Active) { done(); return; }
        Flying = false;
        Resting = false;
        SetProcess(false);
        var from = _pos;
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f =>
        {
            _pos = from.Lerp(to, f) + new Vector2(0, -Mathf.Sin(f * Mathf.Pi) * 26f);
            _painter.Zoom = _art * Mathf.Lerp(1f, 0.2f, f);
            Show(false);
        }), 0f, 1f, seconds).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
        _tween.TweenCallback(Callable.From(() => { End(); done(); }));
    }

    void Show(bool blank)
    {
        _painter.At = _pos - (Vector2)Position;
        _painter.Blank = blank;
        _painter.QueueRedraw();
        ApplyRegion();
    }

    /// <summary>Lets through only a box around the thing as it is now.</summary>
    void ApplyRegion()
    {
        if (!Ready || _painter.Blank) return;
        var c = _painter.At;
        var r = _half * 1.5f + Lead;
        DisplayServer.WindowSetMousePassthrough(new[] { c + new Vector2(-r, -r), c + new Vector2(r, -r), c + new Vector2(r, r), c + new Vector2(-r, r) }, GetWindowId());
    }

    /// <summary>The thing is gone (picked up, or she was interrupted): the window is held and small again.</summary>
    public void End()
    {
        _generation++;
        _tween?.Kill();
        _tween = null;
        Active = false;
        Ready = false;
        Flying = false;
        Resting = false;
        _rested = null;
        SetProcess(false);
        Hold();
        _painter.Blank = true;
        _painter.QueueRedraw();
        Size = IdleSize;
    }

    sealed partial class Painter : Node2D
    {
        public Texture2D? Picture;
        public Vector2 At;
        public float Zoom = 1f, Turn, Alpha = 1f;
        public bool Blank;

        public override void _Draw()
        {
            if (Blank || Picture == null) return;
            DrawSetTransform(At.Round(), Turn, new Vector2(Zoom, Zoom));
            DrawTexture(Picture, -Picture.GetSize() / 2f, new Color(1, 1, 1, Alpha));
        }
    }
}
