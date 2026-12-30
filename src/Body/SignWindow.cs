using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// The signpost she leaves on the ground while she is out on an expedition (Brain.Expedition.cs), with a square let into it for each
/// thing her sack takes, lit for each she has found. She sets it up herself: the window is made ready while she holds the sign in her
/// hand (<see cref="Stand"/>), and the sign drops from there into the ground (<see cref="Plant"/>). Once she is gone it stands there for as long as she is out, so after some seconds it goes to
/// rest: it shrinks about its foot, turns see-through, or both (<see cref="SignRest"/>). The pointer on it brings it back, and so
/// does a new find, for a moment. A click on it calls her back, but only once it is full size again.
/// One small window under the rules of <see cref="OverlayWindow"/>. It keeps its full size all the while; only the outline that
/// lets things through follows the sign, and what it lets through when it grows again has long been drawn empty.
/// </summary>
public partial class SignWindow : OverlayWindow
{
    /// <summary>Seconds at full size: when she has just left, after a new find, and once the pointer is off it.</summary>
    public const double FirstSeconds = 8, NewsSeconds = 3, LeftSeconds = 1;
    const double ShrinkSeconds = 0.35, GrowSeconds = 0.15, DropSeconds = 0.14;
    // how solid the wood and the lit squares stay when faded, at full size and shrunk (a small sign needs more to be readable)
    static readonly (float Wood, float Lit) FadedLarge = (0.35f, 0.7f), FadedSmall = (0.65f, 0.9f);

    // art px in the picture (Art/Pipeline/lily_shop_sign.py, small_one): the first square's corner and the middle of the post's foot
    public static readonly Vector2I Squares = new(7, 8);
    static readonly Vector2 FootDrawn = new(22, 31);
    /// <summary>Where she holds the post (art px in the picture as she carries it, the arrow pointing left: ahead of her as the rig is drawn).</summary>
    public static readonly Vector2 HeldGrip = new(28, 26);
    /// <summary>From that grip down to the post's foot (art px).</summary>
    public const int GripHeight = 5;
    public const int Columns = 6, Holes = 12, Step = 4;

    // At any size, not only at whole screen pixels to an art pixel: the art pixels keep their hard edges and come out equally big
    // (only the screen pixel an edge falls in is mixed). "solid" = how see-through it is.
    static readonly Shader Sharp = new() { Code = """
        shader_type canvas_item;
        uniform float solid = 1.0;
        void fragment() {
            vec2 at = UV / TEXTURE_PIXEL_SIZE;
            vec2 edge = floor(at + 0.5);
            vec4 c = texture(TEXTURE, (edge + clamp((at - edge) / max(fwidth(at), vec2(0.0001)), -0.5, 0.5)) * TEXTURE_PIXEL_SIZE);
            COLOR = vec4(c.rgb, c.a * solid);
        }
        """ };

    static Sprite2D Layer() => new() { TextureFilter = CanvasItem.TextureFilterEnum.Linear, Centered = false, Visible = false, Material = new ShaderMaterial { Shader = Sharp } };

    readonly Sprite2D _picture = Layer(), _lit = Layer();
    readonly Timer _wait = new() { OneShot = true };
    static readonly bool Headless = DisplayServer.GetName() == "headless";      // (nothing is drawn, so there is nothing to wait for)
    Tween? _change;
    Vector2 _foot;                                       // where the post stands, in the window
    float _rest;                                         // 0 = full size and solid, 1 = at rest
    float _lift;                                         // how far above the ground it is while it drops
    bool _shown, _over, _ready, _planted, _counting, _left;
    int _regionTurn;

    public bool Standing { get; private set; }
    /// <summary>It is in the ground (not still in her hand).</summary>
    public bool Planted => _planted;
    /// <summary>The arrow points left: the way she went.</summary>
    public bool PointsLeft => _left;
    Vector2 Foot => _left && _picture.Texture is { } sign ? new Vector2(sign.GetSize().X - FootDrawn.X, FootDrawn.Y) : FootDrawn;
    /// <summary>What it shows: so many of so many.</summary>
    public (int Found, int Room) Shows { get; private set; }
    /// <summary>Small and / or see-through, or on its way there.</summary>
    public bool Resting { get; private set; }
    /// <summary>At full size and solid: now a click counts.</summary>
    public bool Full => !Resting && _rest <= 0.001f;
    /// <summary>Its size (1 = full) and how solid its wood is, right now.</summary>
    public float Shrunk => _picture.Scale.X / BodySprite.ArtScale;
    public float Solid { get; private set; } = 1;
    public event Action? Clicked;

    public SignWindow()
    {
        AddChild(_picture);
        AddChild(_lit);
        AddChild(_wait);
        _wait.Timeout += Rest;
        MouseEntered += () => Hover(true);
        MouseExited += () => Hover(false);
    }

    public override void _EnterTree() => SignRest.Changed += OnSettings;
    public override void _ExitTree() => SignRest.Changed -= OnSettings;

    public void Show(int found, int room)
    {
        if ((found, room) == Shows) return;
        var news = found > Shows.Found && _shown;
        Shows = (found, room);
        DrawLit();
        if (news) Rouse(NewsSeconds);
    }

    /// <summary>
    /// Makes the window ready for a sign with its foot at <paramref name="foot"/> (desktop px), its arrow pointing left or right;
    /// <paramref name="lift"/> = how high over that its foot is while she holds it. Nothing shows before <see cref="Plant"/>.
    /// </summary>
    public async void Stand(Vector2I foot, int found, int room, bool left = false, float lift = 0)
    {
        if (BodySprite.ExpeditionPicture("sign") is not { } picture) return;
        var generation = Restart();
        Hold();
        Standing = true;
        Reset();
        _left = _picture.FlipH = _lit.FlipH = left;
        _lift = Math.Max(0, lift);
        _picture.Texture = picture;
        Shows = (found, room);
        DrawLit();
        var art = BodySprite.ArtScale;
        var above = new Vector2I(0, Mathf.CeilToInt(_lift));
        var box = Fit(new Rect2I(foot - (Vector2I)(Foot * art).Ceil() - above, (Vector2I)(picture.GetSize() * art).Ceil() + above + Vector2I.One));
        Position = box.Position;
        Size = box.Size;
        _foot = foot - box.Position;
        Lay(0);
        if (!Headless && !await Settle(generation)) return;
        _ready = true;
        if (_planted) Drop();
    }

    /// <summary>She lets go of it: it drops out of her hand into the ground.</summary>
    public void Plant()
    {
        if (!Standing || _planted) return;
        _planted = true;
        if (_ready) Drop();
    }

    void Drop()
    {
        _picture.Visible = _lit.Visible = _shown = true;
        var s = (Vector2)Size;
        DisplayServer.WindowSetMousePassthrough(new[] { Vector2.Zero, new Vector2(s.X, 0), s, new Vector2(0, s.Y) }, GetWindowId());
        MousePassthrough = false;
        _change?.Kill();
        _change = CreateTween();
        _change.TweenMethod(Callable.From<float>(lift => { _lift = lift; Lay(_rest); }), _lift, 0f, DropSeconds)
            .SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.In);
        var turn = ++_regionTurn;
        _change.TweenCallback(Callable.From(() => LetThroughLater(turn)));
        if (_counting) _wait.Start(FirstSeconds);
    }

    /// <summary>She is gone: from now on it may go to rest.</summary>
    public void Leave()
    {
        _counting = true;
        if (_shown) _wait.Start(FirstSeconds);
    }

    public void PutAway()
    {
        Cancel();
        Standing = false;
        Hold();
        Reset();
        Size = IdleSize;
    }

    void Reset()
    {
        _change?.Kill();
        _wait.Stop();
        _regionTurn++;
        _rest = 0;
        _lift = 0;
        _shown = _over = _ready = _planted = _counting = Resting = false;
        _picture.Visible = _lit.Visible = false;
    }

    // ---- resting ----

    /// <summary>The pointer came onto it or left it.</summary>
    public void Hover(bool over)
    {
        if (!_shown || _over == over) return;
        _over = over;
        if (over) Rouse(LeftSeconds);
        else _wait.Start(Math.Max(LeftSeconds, _wait.TimeLeft));
    }

    /// <summary>Back to full size, for at least so many seconds (and for as long as the pointer is on it).</summary>
    public void Rouse(double seconds)
    {
        if (!_shown) return;
        _wait.Start(Math.Max(seconds, _wait.TimeLeft));
        if (!Resting) return;
        Resting = false;
        _regionTurn++;
        LetThrough();
        Change(0, GrowSeconds, null);
    }

    /// <summary>It has stood long enough: smaller and / or see-through, as the user likes it.</summary>
    public void Rest()
    {
        if (!_shown || !_counting || _over || Resting || !SignRest.Any) return;
        Resting = true;
        var turn = ++_regionTurn;
        Change(1, ShrinkSeconds, () => LetThroughLater(turn));
    }

    void OnSettings()
    {
        if (!_shown || _over) return;
        // from full size again, so that whichever of the two was switched is seen to change
        Resting = false;
        _change?.Kill();
        _regionTurn++;
        LetThrough();
        Lay(0);
        _wait.Start(LeftSeconds);
    }

    void Change(float to, double seconds, Action? done)
    {
        _change?.Kill();
        _change = CreateTween();
        _change.TweenMethod(Callable.From<float>(Lay), _rest, to, seconds).SetTrans(Tween.TransitionType.Quad).SetEase(Tween.EaseType.Out);
        if (done != null) _change.TweenCallback(Callable.From(done));
    }

    /// <summary>The size of an art pixel at rest: the user's percentage, but never so small that the squares cannot be told apart.</summary>
    static float SmallScale => Math.Min(BodySprite.ArtScale, Math.Max(0.75f, BodySprite.ArtScale * SignRest.Percent / 100f));

    void Lay(float rest)
    {
        _rest = rest;
        var small = SignRest.Shrink ? SmallScale : BodySprite.ArtScale;
        var scale = Mathf.Lerp(BodySprite.ArtScale, small, rest);
        // from half size up to full size it may be more and more see-through
        var large = Mathf.Clamp((small / BodySprite.ArtScale - 0.5f) * 2, 0, 1);
        _picture.Scale = _lit.Scale = Vector2.One * scale;
        _picture.Position = _lit.Position = (_foot - new Vector2(0, _lift) - Foot * scale).Round();
        Solid = SignRest.Fade ? Mathf.Lerp(1, Mathf.Lerp(FadedSmall.Wood, FadedLarge.Wood, large), rest) : 1;
        ((ShaderMaterial)_picture.Material).SetShaderParameter("solid", Solid);
        ((ShaderMaterial)_lit.Material).SetShaderParameter("solid", SignRest.Fade ? Mathf.Lerp(1, Mathf.Lerp(FadedSmall.Lit, FadedLarge.Lit, large), rest) : 1);
    }

    /// <summary>The smaller outline only once the smaller picture has reached the screen, or its edges would be cut off on the way.</summary>
    async void LetThroughLater(int turn)
    {
        for (var i = 0; i < SettleFrames && !Headless; i++)
        {
            await ToSignal(RenderingServer.Singleton, RenderingServer.SignalName.FramePostDraw);
            if (turn != _regionTurn || !IsInsideTree()) return;
        }
        LetThrough();
    }

    /// <summary>Only the sign itself is seen and catches the mouse: its outline, row by row, at the size it is going to be.</summary>
    void LetThrough()
    {
        Outline = OutlineAt(Resting && SignRest.Shrink ? SmallScale : BodySprite.ArtScale);
        if (Outline.Length > 2) DisplayServer.WindowSetMousePassthrough(Outline, GetWindowId());
    }

    /// <summary>What it lets through now (window px).</summary>
    public Vector2[] Outline { get; private set; } = Array.Empty<Vector2>();

    Vector2[] OutlineAt(float scale)
    {
        var image = (Image)_picture.Texture.GetImage().Duplicate();
        if (image.IsCompressed()) image.Decompress();
        if (_left) image.FlipX();
        var from = (_foot - Foot * scale).Round();
        List<Vector2> left = new(), right = new();
        for (var y = 0; y < image.GetHeight(); y++)
        {
            var solid = Enumerable.Range(0, image.GetWidth()).Where(x => image.GetPixel(x, y).A > 0).ToList();
            if (solid.Count == 0) continue;
            foreach (var row in new[] { y, y + 1 })
            {
                left.Add(from + new Vector2(solid[0], row) * scale - new Vector2(1, 0));
                right.Add(from + new Vector2(solid[^1] + 1, row) * scale + new Vector2(1, 0));
            }
        }
        right.Reverse();
        return left.Concat(right).ToArray();
    }

    /// <summary>The lit squares, as a picture that lies on the sign's (the empty ones are in that). A sack of another size than there are squares lights its share.</summary>
    void DrawLit()
    {
        var (found, room) = Shows;
        var lit = room == Holes || room <= 0 ? Math.Min(found, Holes) : Math.Min(Holes, found * Holes / room);
        var size = _picture.Texture is { } sign ? (Vector2I)sign.GetSize() : new Vector2I(50, 31);
        var image = Image.CreateEmpty(size.X, size.Y, false, Image.Format.Rgba8);
        for (var i = 0; i < lit; i++)
        {
            var column = _left ? Columns - 1 - i % Columns : i % Columns;      // (the picture is flipped then: they still fill from the left)
            var at = Squares + new Vector2I(column * Step + 1, i / Columns * Step + 1);
            image.FillRect(new Rect2I(at, new Vector2I(3, 3)), new Color("f2c53a"));
            image.SetPixelv(at, new Color("fff3a6"));
        }
        _lit.Texture = ImageTexture.CreateFromImage(image);
    }

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseMotion) Hover(true);
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) Click();
    }

    /// <summary>One click on it (the mouse, or a test). On a sign at rest it only brings it back: no trip ends by a stray click.</summary>
    public void Click()
    {
        if (!Standing) return;
        if (Full) Clicked?.Invoke();
        else Rouse(NewsSeconds);
    }
}
