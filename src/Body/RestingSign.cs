using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// A sign that stands on the ground for a good while, so after some seconds it goes to rest: it shrinks about its foot, turns
/// see-through, or both (<see cref="SignRest"/>, each sign its own). The pointer on it brings it back. It is made ready unseen
/// (<see cref="Prepare"/>) and drops into the ground (<see cref="Plant"/>); <see cref="Leave"/> = from now on it may go to rest.
/// One small window under the rules of <see cref="OverlayWindow"/>. It keeps its full size all the while; only the outline that
/// lets things through follows the sign, and what it lets through when it grows again has long been drawn empty.
/// </summary>
public abstract partial class RestingSign : OverlayWindow
{
    protected override bool CatchesClicks => true;
    /// <summary>Seconds at full size: when it has just been put up, after news, and once the pointer is off it.</summary>
    public const double FirstSeconds = 8, NewsSeconds = 3, LeftSeconds = 1;
    const double ShrinkSeconds = 0.35, GrowSeconds = 0.15, DropSeconds = 0.14, GoSeconds = 0.3;
    // how solid it stays when faded, at full size and shrunk (a small sign needs more to be readable)
    static readonly float FadedLarge = 0.35f, FadedSmall = 0.65f;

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

    protected static Sprite2D Layer() => new() { TextureFilter = CanvasItem.TextureFilterEnum.Linear, Centered = false, Visible = false, Material = new ShaderMaterial { Shader = Sharp } };

    readonly SignRest _how;
    protected readonly Sprite2D _picture = Layer();
    /// <summary>A second picture that lies on the first and stays more solid (the lit squares), or null.</summary>
    protected Sprite2D? _onTop;
    readonly Timer _wait = new() { OneShot = true };
    protected static readonly bool Headless = DisplayServer.GetName() == "headless";      // (nothing is drawn, so there is nothing to wait for)
    Tween? _change;
    Vector2 _foot;                                       // where the post stands, in the window
    float _rest;                                         // 0 = full size and solid, 1 = at rest
    float _lift;                                         // how far above the ground it is while it drops
    float _going = 1;                                    // 1 = here, 0 = packed up
    bool _over, _ready, _planted, _counting;
    protected bool _shown, _left;
    int _regionTurn;

    /// <summary>The middle of the post's foot (art px in the picture, not flipped).</summary>
    protected abstract Vector2 FootDrawn { get; }
    Vector2 Foot => _left && _picture.Texture is { } sign ? new Vector2(sign.GetSize().X - FootDrawn.X, FootDrawn.Y) : FootDrawn;

    public bool Standing { get; private set; }
    /// <summary>It is in the ground (not still in her hand).</summary>
    public bool Planted => _planted;
    /// <summary>Small and / or see-through, or on its way there.</summary>
    public bool Resting { get; private set; }
    /// <summary>At full size and solid: now a click counts.</summary>
    public bool Full => !Resting && _rest <= 0.001f;
    /// <summary>Its size (1 = full) and how solid its wood is, right now.</summary>
    public float Shrunk => _picture.Scale.X / BodySprite.ArtScale;
    public float Solid { get; private set; } = 1;
    public event Action? Clicked;

    protected RestingSign(SignRest how)
    {
        _how = how;
        AddChild(_picture);
        AddChild(_wait);
        _wait.Timeout += Rest;
        MouseEntered += () => Hover(true);
        MouseExited += () => Hover(false);
    }

    public override void _EnterTree() => _how.Changed += OnSettings;
    public override void _ExitTree() => _how.Changed -= OnSettings;

    /// <summary>
    /// Makes the window ready for a sign with its foot at <paramref name="foot"/> (desktop px), flipped if <paramref name="left"/>;
    /// <paramref name="lift"/> = how high over that its foot is at first. Nothing shows before <see cref="Plant"/>.
    /// </summary>
    protected async void Prepare(Texture2D picture, Vector2I foot, bool left, float lift)
    {
        var generation = Restart();
        Hold();
        Standing = true;
        Reset();
        _left = _picture.FlipH = left;
        if (_onTop != null) _onTop.FlipH = left;
        _lift = Math.Max(0, lift);
        _picture.Texture = picture;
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

    /// <summary>It drops into the ground (out of her hand, say).</summary>
    public void Plant()
    {
        if (!Standing || _planted) return;
        _planted = true;
        if (_ready) Drop();
    }

    void Drop()
    {
        _picture.Visible = _shown = true;
        if (_onTop != null) _onTop.Visible = true;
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

    /// <summary>From now on it may go to rest.</summary>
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

    /// <summary>It fades away where it stands, and is gone.</summary>
    public void PackUp()
    {
        if (!_shown) { PutAway(); return; }
        Standing = false;
        _wait.Stop();
        _shown = false;
        _change?.Kill();
        _change = CreateTween();
        _change.TweenMethod(Callable.From<float>(here => { _going = here; Lay(_rest); }), 1f, 0f, GoSeconds);
        _change.TweenCallback(Callable.From(PutAway));
    }

    void Reset()
    {
        _change?.Kill();
        _wait.Stop();
        _regionTurn++;
        _rest = 0;
        _lift = 0;
        _shown = _over = _ready = _planted = _counting = Resting = false;
        _going = 1;
        _picture.Visible = false;
        if (_onTop != null) _onTop.Visible = false;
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
        if (!_shown || !_counting || _over || Resting || !_how.Any) return;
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
    float SmallScale => Math.Min(BodySprite.ArtScale, Math.Max(0.75f, BodySprite.ArtScale * _how.Percent / 100f));

    void Lay(float rest)
    {
        _rest = rest;
        var small = _how.Shrink ? SmallScale : BodySprite.ArtScale;
        var scale = Mathf.Lerp(BodySprite.ArtScale, small, rest);
        // from half size up to full size it may be more and more see-through
        var large = Mathf.Clamp((small / BodySprite.ArtScale - 0.5f) * 2, 0, 1);
        _picture.Scale = Vector2.One * scale;
        _picture.Position = (_foot - new Vector2(0, _lift) - Foot * scale).Round();
        Solid = (_how.Fade ? Mathf.Lerp(1, Mathf.Lerp(FadedSmall, FadedLarge, large), rest) : 1) * _going;
        ((ShaderMaterial)_picture.Material).SetShaderParameter("solid", Solid);
        if (_onTop == null) return;
        (_onTop.Scale, _onTop.Position) = (_picture.Scale, _picture.Position);
        ((ShaderMaterial)_onTop.Material).SetShaderParameter("solid", (_how.Fade ? Mathf.Lerp(1, Mathf.Lerp(0.9f, 0.7f, large), rest) : 1) * _going);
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
        Outline = OutlineAt(Resting && _how.Shrink ? SmallScale : BodySprite.ArtScale);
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

    public override void _Input(InputEvent e)
    {
        if (e is InputEventMouseMotion) Hover(true);
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Left, Pressed: true }) Click();
        if (e is InputEventMouseButton { ButtonIndex: MouseButton.Right, Pressed: true }) RightClick();
    }

    /// <summary>One click on it (the mouse, or a test). On a sign at rest it only brings it back: nothing happens by a stray click.</summary>
    public void Click()
    {
        if (!Standing) return;
        if (Full) Clicked?.Invoke();
        else Rouse(NewsSeconds);
    }

    public virtual void RightClick() { }
}
