using System;
using Godot;

namespace Lily.Intro;

/// <summary>
/// The crystal of the first-run intro: a window of its own on the desktop. A portal opens, the crystal rises out of it and
/// hovers, bobbing, while light plays over and around it; each click cracks and shakes it, and the last one bursts it into
/// the pieces it cracked into (the director then lets Lily out). The crystal's art is grey and is tinted with the colour of
/// the desktop background. This window shows only the crystal (its outline is what catches the clicks); the light, the
/// portal and everything that flies is in <see cref="CrystalFx"/>, a click-through window around it.
/// </summary>
public partial class CrystalWindow : Window
{
    public static readonly Vector2I Box = new(200, 270);
    static readonly Vector2 Centre = new(Box.X / 2f, 122f);  // the resting crystal's middle in the window
    static readonly Vector2 FootAt = new(Box.X / 2f, 230);  // where she stands: centre of the portal
    const float RegionPad = 12f;                            // room around the outline for the bob and the shake
    const float BobUp = 7f, BobDown = 4f, BobSeconds = 1.5f;

    readonly Color _tint;
    readonly CrystalArt _art;
    readonly CrystalFx _fx;
    readonly Texture2D[] _portalFrames = new Texture2D[6];
    readonly Node2D _holder = new();                        // bobs; the crystal inside it shakes
    readonly Timer _glintTimer = new() { OneShot = true };
    Sprite2D _crystal = null!, _shine = null!;
    AnimatedSprite2D _glint = null!;
    readonly AnimatedSprite2D[] _twinkles = new AnimatedSprite2D[5];
    Tween? _bob, _shake;
    readonly RandomNumberGenerator _rng = new();

    /// <summary>The crystal has risen and can be clicked.</summary>
    public bool Ready { get; private set; }
    public bool Broken { get; private set; }
    public int Clicks { get; private set; }
    public int ClicksNeeded { get; set; }                   // one click per crack, then it shatters

    /// <summary>The crystal was clicked (not the last time).</summary>
    public event Action? Cracked;
    public event Action? Appeared;
    /// <summary>The last click: the crystal has shattered.</summary>
    public event Action? Shattered;

    /// <summary>Speeds the portal and the rising/sinking up (the quiet test; 1 = as drawn).</summary>
    public float Speed { get; set; } = 1f;

    /// <summary>False for the crystal that only swallows or releases her: it cannot be cracked.</summary>
    public bool Interactive { get; set; } = true;

    /// <summary>Set: the next click does this instead of cracking it (once).</summary>
    public Action? Tapped { get; set; }

    /// <summary>It shakes as if something in it wanted out.</summary>
    public void Rattle() { if (Ready && !Broken) Shake(5f, 0.05f); }

    /// <summary>The crystal has sunk back into its portal and the window is hidden again.</summary>
    public event Action? Closed;

    /// <summary>Raises a window above other always-on-top windows (set by the app).</summary>
    public Action<long>? Raise { get; set; }

    /// <summary>The light, the portal and the flying pieces around the crystal.</summary>
    public CrystalFx Fx => _fx;

    /// <summary>The crystal is shaking from a click right now.</summary>
    public bool Shaking => _shake != null && _shake.IsValid() && _shake.IsRunning();

    public CrystalWindow(Color tint)
    {
        _tint = tint;
        _art = new CrystalArt();
        ClicksNeeded = _art.Stages + 1;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unfocusable = true;
        Size = Box;
        Visible = false;
        // only the crystal itself catches clicks; the rest of the window lets them through to whatever is underneath.
        // (The outline is also all the window shows, so it has room for the bob and the shake.)
        var corner = Centre - _art.ScreenSize / 2f;
        var poly = new Vector2[_art.Outline.Length];
        for (var i = 0; i < poly.Length; i++)
        {
            var p = corner + _art.Outline[i] * _art.Scale;
            poly[i] = p + (p - Centre).Normalized() * RegionPad;
        }
        MousePassthroughPolygon = poly;
        _fx = new CrystalFx(_art, tint) { CrystalOffset = () => _holder.Position - Centre + _crystal.Position };
    }

    public override void _Ready()
    {
        _rng.Randomize();
        for (var i = 0; i < 6; i++) _portalFrames[i] = GD.Load<Texture2D>($"res://assets/ui/portal_{i}.png");
        var scale = new Vector2(_art.Scale, _art.Scale);
        _holder.Position = Centre;
        _crystal = new Sprite2D { Texture = _art.Bodies[0], Scale = scale, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        // the crystal's own colour is its SelfModulate, so the white shine and the passing light on top of it (its children) stay
        // untinted, while fading, bobbing and shaking the crystal carries them along; the cracks are part of the body art
        _crystal.SelfModulate = _tint;
        _crystal.Modulate = new Color(1, 1, 1, 0);
        _shine = new Sprite2D { Texture = _art.Shines[0], TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        _crystal.AddChild(_shine);
        var glint = new SpriteFrames();
        glint.AddAnimation("glint");
        glint.SetAnimationSpeed("glint", 18);
        glint.SetAnimationLoop("glint", false);
        foreach (var f in _art.Glints) glint.AddFrame("glint", f);
        _glint = new AnimatedSprite2D { SpriteFrames = glint, Animation = "glint", Visible = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
        _glint.AnimationFinished += () => _glint.Visible = false;
        _crystal.AddChild(_glint);
        var twinkle = CrystalFx.TwinkleFrames(_art);
        for (var i = 0; i < _twinkles.Length; i++)
        {
            var t = new AnimatedSprite2D { SpriteFrames = twinkle, Animation = "twinkle", Visible = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
            t.AnimationFinished += () => t.Visible = false;
            _twinkles[i] = t;
            _crystal.AddChild(t);
        }
        _fx.TwinkleOnCrystal = Twinkle;
        _holder.AddChild(_crystal);
        AddChild(_holder);
        AddChild(_glintTimer);
        _glintTimer.Timeout += () =>
        {
            if (!Ready || Broken) return;
            _glint.Visible = true;
            _glint.Play("glint");
            _glintTimer.Start(_rng.RandfRange(2.2f, 5f));
        };
        _fx.Portal.Texture = _portalFrames[0];
        _fx.Portal.Position = new Vector2(CrystalFx.Box / 2f - 32 * 3, CrystalFx.Box / 2f + FootAt.Y - Centre.Y - 12 * 3);
        AddChild(_fx);
    }

    /// <summary>Puts the window in the middle of the usable screen area (the portal floats there; she drops out of it).</summary>
    public void Place(Rect2I usable)
    {
        Position = new Vector2I(usable.Position.X + usable.Size.X / 2 - Box.X / 2, usable.Position.Y + usable.Size.Y / 2 - (int)FootAt.Y);
    }

    /// <summary>Where her feet are when she drops out of the crystal: the middle of the portal (desktop pixels).</summary>
    public Vector2I FootPoint => Position + new Vector2I((int)FootAt.X, (int)FootAt.Y);

    long Handle(Window w) => DisplayServer.WindowGetNativeHandle(DisplayServer.HandleType.WindowHandle, w.GetWindowId());

    void PlayPortal(Tween t, int from, int to, double seconds) =>
        t.TweenMethod(Callable.From<int>(f => _fx.Portal.Texture = _portalFrames[f]), from, to, seconds / Speed);

    /// <summary>The portal opens, the crystal rises out of it, the portal closes; then it hovers and the light comes on.</summary>
    public void Appear()
    {
        Visible = true;
        _fx.Open(Position + new Vector2I((int)Centre.X, (int)Centre.Y));
        Raise?.Invoke(Handle(_fx));
        Raise?.Invoke(Handle(this));                        // the crystal last: it is in front of the portal and the light
        _fx.Portal.Visible = true;
        _holder.Position = Centre + new Vector2(0, 40);
        var t = CreateTween();
        PlayPortal(t, 0, 5, 0.6);
        t.TweenProperty(_crystal, "modulate:a", 1f, 0.7 / Speed);
        t.Parallel().TweenProperty(_holder, "position:y", Centre.Y, 0.7 / Speed).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
        PlayPortal(t, 5, 0, 0.5);
        t.TweenCallback(Callable.From(() =>
        {
            _fx.Portal.Visible = false;
            Ready = true;
            StartBob();
            _fx.Light(true);
            _glintTimer.Start(0.6);
            Appeared?.Invoke();
        }));
    }

    /// <summary>Where the middle of the crystal is on the desktop: what she is sucked into and shot out of.</summary>
    public Vector2 CentrePoint => (Vector2)Position + Centre;

    /// <summary>A flash: the crystal lights up white and settles back (it has swallowed her, or let her out).</summary>
    public void Flash()
    {
        _crystal.SelfModulate = Colors.White;
        CreateTween().TweenProperty(_crystal, "self_modulate", _tint, 0.45 / Speed);
        _fx.Flash();
    }

    /// <summary>The crystal sinks back into the portal (the reverse of <see cref="Appear"/>), then the window hides and <see cref="Closed"/> is raised.</summary>
    public void Close()
    {
        Ready = false;
        _bob?.Kill();
        _shake?.Kill();
        _glintTimer.Stop();
        _fx.Light(false, 0.35 / Speed);
        _fx.Portal.Visible = true;
        var rest = _holder.Position.Y;
        var t = CreateTween();
        PlayPortal(t, 0, 5, 0.35);
        t.TweenProperty(_crystal, "modulate:a", 0f, 0.6 / Speed);
        t.Parallel().TweenProperty(_holder, "position:y", rest + 40f, 0.6 / Speed).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
        PlayPortal(t, 5, 0, 0.4);
        t.TweenCallback(Callable.From(() =>
        {
            _fx.Portal.Visible = false;
            _fx.End();
            Visible = false;
            Closed?.Invoke();
        }));
    }

    void StartBob()
    {
        _bob?.Kill();
        _bob = CreateTween().SetLoops();
        _bob.TweenProperty(_holder, "position:y", Centre.Y - BobUp, BobSeconds).SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
        _bob.TweenProperty(_holder, "position:y", Centre.Y + BobDown, BobSeconds).SetTrans(Tween.TransitionType.Sine).SetEase(Tween.EaseType.InOut);
    }

    /// <summary>A twinkle on the crystal itself, at a point of its art (it moves with the crystal).</summary>
    void Twinkle(Vector2 artPoint)
    {
        if (Broken) return;
        foreach (var t in _twinkles)
        {
            if (t.Visible) continue;
            t.Position = artPoint - (Vector2)_art.Size / 2f;
            t.Visible = true;
            t.Play("twinkle");
            return;
        }
    }

    /// <summary>A short, dying rattle: the crystal jumps about and tips from side to side, then is still again.</summary>
    void Shake(float pixels, float tilt)
    {
        _shake?.Kill();
        _shake = CreateTween();
        const int steps = 7;
        for (var i = 0; i < steps; i++)
        {
            var k = 1f - i / (float)steps;
            var to = new Vector2(_rng.RandfRange(-1, 1), _rng.RandfRange(-0.6f, 0.6f)) * pixels * k;
            var side = i % 2 == 0 ? 1 : -1;
            _shake.TweenProperty(_crystal, "position", to.Round(), 0.035);
            _shake.Parallel().TweenProperty(_crystal, "rotation", side * tilt * k, 0.035);
        }
        _shake.TweenProperty(_crystal, "position", Vector2.Zero, 0.04);
        _shake.Parallel().TweenProperty(_crystal, "rotation", 0f, 0.04);
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) Click();
    }

    /// <summary>One click on the crystal (the mouse, or a test).</summary>
    public void Click()
    {
        if (Ready && !Broken && Tapped is { } tapped) { Tapped = null; tapped(); return; }
        if (!Ready || Broken || !Interactive) return;
        Clicks++;
        if (Clicks >= ClicksNeeded) { Shatter(); return; }
        var stage = Math.Clamp(Clicks, 1, _art.Stages);
        _crystal.Texture = _art.Bodies[stage];
        _shine.Texture = _art.Shines[stage];
        _crystal.SelfModulate = _tint.Lerp(Colors.White, 0.85f);                  // a flash, then back to its colour
        CreateTween().TweenProperty(_crystal, "self_modulate", _tint, 0.3);
        Shake(4f + 1.2f * stage, 0.035f + 0.012f * stage);                        // each crack rattles it harder
        _fx.Burst(_art.CrackPoints[stage - 1], 4 + stage);
        Cracked?.Invoke();
    }

    void Shatter()
    {
        Broken = true;
        _bob?.Kill();
        _shake?.Kill();
        _glintTimer.Stop();
        _fx.Shatter();                                                            // the pieces start exactly where the crystal is
        _crystal.Visible = false;
        Shattered?.Invoke();
        var hide = CreateTween();
        hide.TweenInterval(1.4);
        hide.TweenCallback(Callable.From(() =>
        {
            _fx.End();
            Visible = false;
        }));
    }
}

/// <summary>The crystal's colour: the average colour of the desktop background, made lively enough to glow. Read once, in the intro, and never stored.</summary>
public static class CrystalTint
{
    public static readonly Color Fallback = new(0.62f, 0.52f, 1.0f);

    public static Color FromWallpaper(string path)
    {
        try
        {
            if (path.Length == 0 || !System.IO.File.Exists(path)) return Fallback;
            var bytes = System.IO.File.ReadAllBytes(path);
            var img = new Image();
            var ok = img.LoadJpgFromBuffer(bytes) == Error.Ok || img.LoadPngFromBuffer(bytes) == Error.Ok
                || img.LoadBmpFromBuffer(bytes) == Error.Ok || img.LoadWebpFromBuffer(bytes) == Error.Ok;
            if (!ok || img.IsEmpty()) return Fallback;
            img.Resize(1, 1, Image.Interpolation.Lanczos);
            var c = img.GetPixel(0, 0);
            return Color.FromHsv(c.H, Mathf.Max(c.S, 0.45f), 0.95f);
        }
        catch (Exception)
        {
            return Fallback;
        }
    }
}
