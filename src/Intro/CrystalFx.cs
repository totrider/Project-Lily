using System;
using Godot;

namespace Lily.Intro;

/// <summary>The crystal's pictures and numbers, as the art script wrote them (<c>assets/ui/crystal.json</c>).</summary>
public sealed class CrystalArt
{
    const string Dir = "res://assets/ui/";

    public readonly Vector2I Size;            // art pixels
    public readonly int Scale;                // art pixels to screen pixels
    public readonly int Stages;               // clicks that crack it before the one that shatters it
    public readonly Vector2[] Outline;        // art pixels: the click area
    public readonly Texture2D[] Bodies, Shines;       // whole, then one per crack
    public readonly Texture2D[] Glints, Rays, Twinkles, PieceBodies, PieceShines;
    public readonly Vector2[] PieceCentres;   // art pixels
    public readonly Vector2[] CrackPoints, TwinklePoints;
    public readonly Texture2D Halo;

    public Vector2 ScreenSize => (Vector2)Size * Scale;

    public CrystalArt()
    {
        var d = Json.ParseString(FileAccess.GetFileAsString(Dir + "crystal.json")).AsGodotDictionary();
        Size = Pair(d["size"]);
        Scale = (int)d["scale"];
        Stages = (int)d["stages"];
        Outline = Points(d["outline"]);
        CrackPoints = Points(d["crack_points"]);
        TwinklePoints = Points(d["twinkle_points"]);

        Bodies = new Texture2D[Stages + 1];
        Shines = new Texture2D[Stages + 1];
        Bodies[0] = GD.Load<Texture2D>(Dir + "crystal.png");
        Shines[0] = GD.Load<Texture2D>(Dir + "crystal_shine.png");
        for (var i = 1; i <= Stages; i++)
        {
            Bodies[i] = GD.Load<Texture2D>($"{Dir}crystal_c{i}.png");
            Shines[i] = GD.Load<Texture2D>($"{Dir}crystal_shine_c{i}.png");
        }
        Glints = Frames("crystal_glint_{0:00}.png", (int)d["glint_frames"]);
        Rays = Frames("crystal_rays_{0:00}.png", (int)d["ray_frames"]);
        Twinkles = Frames("sparkle_{0}.png", 4);
        Halo = GD.Load<Texture2D>(Dir + "crystal_halo.png");

        var pieces = d["pieces"].AsGodotArray();
        PieceBodies = Frames("crystal_piece_{0:00}.png", pieces.Count);
        PieceShines = Frames("crystal_piece_shine_{0:00}.png", pieces.Count);
        PieceCentres = new Vector2[pieces.Count];
        for (var i = 0; i < pieces.Count; i++)
        {
            var p = pieces[i].AsGodotDictionary();
            PieceCentres[i] = (Vector2)Pair(p["at"]) + (Vector2)Pair(p["size"]) / 2f;
        }
    }

    static Texture2D[] Frames(string pattern, int count)
    {
        var frames = new Texture2D[count];
        for (var i = 0; i < count; i++) frames[i] = GD.Load<Texture2D>(Dir + string.Format(pattern, i));
        return frames;
    }

    static Vector2I Pair(Variant v)
    {
        var a = v.AsGodotArray();
        return new Vector2I((int)a[0], (int)a[1]);
    }

    static Vector2[] Points(Variant v)
    {
        var a = v.AsGodotArray();
        var points = new Vector2[a.Count];
        for (var i = 0; i < a.Count; i++) points[i] = Pair(a[i]);
        return points;
    }
}

/// <summary>
/// Everything around the crystal that is not the crystal: the glow, the beams of light, the twinkles, the portal, the chips
/// that fly off a crack and the pieces it bursts into. A click-through window of its own, centred on the crystal and much
/// bigger than it (the crystal's own window lets only the crystal's outline through, because that outline is also what
/// catches the clicks). It lies BEHIND the crystal's window: the crystal rises out of the portal in front of it.
///
/// It follows the window region rule for a window that comes and goes: shown once, a few pixels big and held; made big
/// while held; drawn empty a few frames; only then let through. Nothing here runs per frame: tweens, looping sprite
/// animations and one-shot timers.
/// </summary>
public partial class CrystalFx : Window
{
    public const int Box = 760;
    const float Gravity = 1100f;
    static readonly Vector2 Mid = new(Box / 2f, Box / 2f);
    static readonly Vector2[] HeldRegion = { new(0, 0), new(2, 0), new(0, 2) };
    static readonly Vector2[] ShownRegion = { new(2, 2), new(Box - 2, 2), new(Box - 2, Box - 2), new(2, Box - 2) };
    static readonly Vector2I IdleSize = new(8, 8);
    static readonly int[] TwinkleOrder = { 0, 1, 2, 3, 2, 1, 0 };

    readonly CrystalArt _art;
    readonly Color _tint;
    readonly Node2D _stage = new() { Visible = false };          // everything that is drawn
    readonly Node2D _light = new() { Modulate = new Color(1, 1, 1, 0) };
    readonly Sprite2D _halo, _flash;
    readonly AnimatedSprite2D _rays;
    readonly AnimatedSprite2D[] _twinkles = new AnimatedSprite2D[10];
    readonly Timer _twinkleTimer = new() { OneShot = true };
    readonly RandomNumberGenerator _rng = new();
    Tween? _fade, _pulse;
    int _generation;

    /// <summary>The portal's picture: the crystal's window plays its frames.</summary>
    public Sprite2D Portal { get; }

    /// <summary>How far the crystal is from its resting place right now (it bobs and shakes), in screen pixels.</summary>
    public Func<Vector2> CrystalOffset { get; set; } = () => Vector2.Zero;

    /// <summary>The light is on (glow, beams, twinkles).</summary>
    public bool Lit { get; private set; }

    /// <summary>Pieces in the air right now.</summary>
    public int Flying { get; private set; }

    public CrystalFx(CrystalArt art, Color tint)
    {
        _art = art;
        _tint = tint;
        Visible = false;
        Borderless = true;
        Transparent = true;
        TransparentBg = true;
        AlwaysOnTop = true;
        Unfocusable = true;
        MousePassthrough = true;
        Lily.Platform.OverlayWindow.NeverCatchClicks(this);
        Size = IdleSize;
        _rng.Randomize();
        var pale = tint.Lerp(Colors.White, 0.5f);

        _halo = new Sprite2D { Texture = art.Halo, Position = Mid, Scale = new Vector2(3, 3), TextureFilter = CanvasItem.TextureFilterEnum.Nearest, SelfModulate = new Color(pale, 0.7f) };
        _light.AddChild(_halo);

        var rayFrames = new SpriteFrames();
        rayFrames.AddAnimation("rays");
        rayFrames.SetAnimationSpeed("rays", 8);
        rayFrames.SetAnimationLoop("rays", true);
        foreach (var f in art.Rays) rayFrames.AddFrame("rays", f);
        _rays = new AnimatedSprite2D { SpriteFrames = rayFrames, Animation = "rays", Position = Mid, Scale = new Vector2(art.Scale, art.Scale), TextureFilter = CanvasItem.TextureFilterEnum.Nearest, SelfModulate = tint.Lerp(Colors.White, 0.65f) };
        _light.AddChild(_rays);
        _stage.AddChild(_light);

        Portal = new Sprite2D { Centered = false, Scale = new Vector2(3, 3), TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
        _stage.AddChild(Portal);

        _flash = new Sprite2D { Texture = art.Halo, Position = Mid, Scale = new Vector2(4, 4), TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Modulate = new Color(1, 1, 1, 0) };
        _stage.AddChild(_flash);

        var twinkleFrames = TwinkleFrames(art);
        for (var i = 0; i < _twinkles.Length; i++)
        {
            var t = new AnimatedSprite2D { SpriteFrames = twinkleFrames, Animation = "twinkle", Visible = false, TextureFilter = CanvasItem.TextureFilterEnum.Nearest };
            t.AnimationFinished += () => t.Visible = false;
            _twinkles[i] = t;
            _stage.AddChild(t);
        }
        AddChild(_stage);
        AddChild(_twinkleTimer);
        _twinkleTimer.Timeout += () =>
        {
            if (!Lit) return;
            TwinkleSomewhere();
            _twinkleTimer.Start(_rng.RandfRange(0.10f, 0.42f));
        };
    }

    /// <summary>The twinkle as an animation ("twinkle", plays once): a dot opens into a star and closes again.</summary>
    public static SpriteFrames TwinkleFrames(CrystalArt art)
    {
        var frames = new SpriteFrames();
        frames.AddAnimation("twinkle");
        frames.SetAnimationSpeed("twinkle", 14);
        frames.SetAnimationLoop("twinkle", false);
        foreach (var f in TwinkleOrder) frames.AddFrame("twinkle", art.Twinkles[f]);
        return frames;
    }

    /// <summary>
    /// A twinkle ON the crystal, at a point of its art. This window lies behind the crystal's (so the portal and the light are
    /// behind it), so the crystal's own window draws these.
    /// </summary>
    public Action<Vector2>? TwinkleOnCrystal { get; set; }

    /// <summary>Top-left of the resting crystal in this window.</summary>
    Vector2 Corner => Mid - _art.ScreenSize / 2f;

    void Hold() => DisplayServer.WindowSetMousePassthrough(HeldRegion, GetWindowId());

    /// <summary>Puts the window around the crystal's centre (desktop pixels). What it draws shows a few frames later.</summary>
    public async void Open(Vector2I centre)
    {
        var generation = ++_generation;
        _stage.Visible = false;
        if (!Visible)
        {
            Size = IdleSize;
            Position = centre - new Vector2I(Box / 2, Box / 2);
            Visible = true;
        }
        Hold();
        Position = centre - new Vector2I(Box / 2, Box / 2);
        Size = new Vector2I(Box, Box);
        for (var i = 0; i < 3; i++)
        {
            await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
            if (generation != _generation || !IsInsideTree()) return;
        }
        DisplayServer.WindowSetMousePassthrough(ShownRegion, GetWindowId());
        _stage.Visible = true;
    }

    /// <summary>Put away: held, empty and small again (it stays shown).</summary>
    public void End()
    {
        _generation++;
        Light(false, 0);
        _stage.Visible = false;
        if (!Visible) return;
        Hold();
        Size = IdleSize;
    }

    /// <summary>Fades the glow, the beams and the twinkles in or out.</summary>
    public void Light(bool on, double seconds = 0.6)
    {
        Lit = on;
        _fade?.Kill();
        if (seconds <= 0) _light.Modulate = new Color(1, 1, 1, on ? 1 : 0);
        else
        {
            _fade = CreateTween();
            _fade.TweenProperty(_light, "modulate:a", on ? 1f : 0f, seconds);
        }
        if (on)
        {
            _rays.Play("rays");
            _twinkleTimer.Start(0.2);
            _pulse?.Kill();
            _pulse = CreateTween().SetLoops();
            _pulse.TweenProperty(_halo, "self_modulate:a", 0.95f, 1.7).SetTrans(Tween.TransitionType.Sine);
            _pulse.TweenProperty(_halo, "self_modulate:a", 0.5f, 1.7).SetTrans(Tween.TransitionType.Sine);
        }
        else
        {
            _twinkleTimer.Stop();
            _pulse?.Kill();
            if (seconds <= 0) _rays.Stop();
        }
    }

    /// <summary>A burst of white light around the crystal.</summary>
    public void Flash(float strength = 1f)
    {
        _flash.Modulate = new Color(1, 1, 1, Mathf.Min(1f, strength));
        CreateTween().TweenProperty(_flash, "modulate:a", 0f, 0.45);
        for (var i = 0; i < 4; i++) TwinkleAt(Mid + new Vector2(_rng.RandfRange(-90, 90), _rng.RandfRange(-110, 110)), 3);
    }

    /// <summary>A crack opened at <paramref name="artPoint"/> (the crystal's art pixels): chips fly off and it twinkles there.</summary>
    public void Burst(Vector2 artPoint, int chips)
    {
        var at = Corner + artPoint * _art.Scale + CrystalOffset();
        for (var i = 0; i < Lily.Body.Effects.Few(chips); i++)
        {
            var size = _rng.Randf() < 0.4f ? 6f : 4f;
            var chip = new Polygon2D
            {
                Polygon = new Vector2[] { new(-size / 2, -size / 2), new(size / 2, -size / 2), new(size / 2, size / 2), new(-size / 2, size / 2) },
                Color = i % 3 == 0 ? Colors.White : _tint.Lerp(Colors.White, _rng.RandfRange(0f, 0.4f)),
            };
            _stage.AddChild(chip);
            var dir = Vector2.Up.Rotated(_rng.RandfRange(-1.9f, 1.9f));
            Throw(chip, at, dir * _rng.RandfRange(120, 330), _rng.RandfRange(0.4f, 0.7f), 0);
        }
        TwinkleOnCrystal?.Invoke(artPoint);
        Flash(0.35f);
    }

    /// <summary>The crystal bursts: its pieces (cut along the cracks) start where they sat and shoot off in random directions, turning, falling and fading.</summary>
    public void Shatter()
    {
        var offset = CrystalOffset();
        var middle = (Vector2)_art.Size / 2f;
        for (var i = 0; i < _art.PieceBodies.Length; i++)
        {
            var piece = new Sprite2D { Texture = _art.PieceBodies[i], Scale = new Vector2(_art.Scale, _art.Scale), TextureFilter = CanvasItem.TextureFilterEnum.Nearest, SelfModulate = _tint };
            piece.AddChild(new Sprite2D { Texture = _art.PieceShines[i], TextureFilter = CanvasItem.TextureFilterEnum.Nearest });
            _stage.AddChild(piece);
            var outward = _art.PieceCentres[i] - middle;
            var dir = (outward.LengthSquared() > 1f ? outward.Normalized() : Vector2.Up).Rotated(_rng.RandfRange(-0.9f, 0.9f));
            var velocity = dir * _rng.RandfRange(220, 480) + new Vector2(0, -140);
            Flying++;
            Throw(piece, Corner + _art.PieceCentres[i] * _art.Scale + offset, velocity, _rng.RandfRange(0.6f, 0.95f), _rng.RandfRange(-7f, 7f), () => Flying--);
        }
        Burst(middle, 16);
        Flash(1f);
        Light(false, 0.5);
    }

    /// <summary>Throws a thing: it flies from <paramref name="from"/> with <paramref name="velocity"/>, falls, turns, fades over the later part of its life and is gone.</summary>
    void Throw(Node2D thing, Vector2 from, Vector2 velocity, float life, float spin, Action? gone = null)
    {
        thing.Position = from;
        var t = CreateTween();
        t.TweenMethod(Callable.From<float>(s =>
        {
            thing.Position = (from + velocity * s + new Vector2(0, 0.5f * Gravity * s * s)).Round();
            thing.Rotation = spin * s;
        }), 0f, life, life);
        t.Parallel().TweenProperty(thing, "modulate:a", 0f, life * 0.6f).SetDelay(life * 0.4f);
        t.TweenCallback(Callable.From(() =>
        {
            gone?.Invoke();
            thing.QueueFree();
        }));
    }

    void TwinkleSomewhere()
    {
        if (_rng.Randf() < 0.55f && _art.TwinklePoints.Length > 0)
        {
            var p = _art.TwinklePoints[_rng.RandiRange(0, _art.TwinklePoints.Length - 1)];
            TwinkleOnCrystal?.Invoke(p);
        }
        else
        {
            var a = _rng.RandfRange(0, Mathf.Tau);
            var r = _rng.RandfRange(0.45f, 1f);
            TwinkleAt(Mid + new Vector2(Mathf.Cos(a) * 150 * r, Mathf.Sin(a) * 175 * r), _rng.Randf() < 0.25f ? 3 : 2);
        }
    }

    void TwinkleAt(Vector2 at, int size)
    {
        foreach (var t in _twinkles)
        {
            if (t.Visible) continue;
            t.Position = at.Round();
            t.Scale = new Vector2(size, size);
            t.Visible = true;
            t.Play("twinkle");
            return;
        }
    }
}
