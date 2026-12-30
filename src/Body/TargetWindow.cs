using System;
using System.Collections.Generic;
using Godot;
using Lily.Platform;

namespace Lily.Body;

/// <summary>
/// Her practice target: a rope disc on a post, and the arrows sticking in it (Art/Pipeline/lily_target.py). A click-through effect
/// window under the rules of <see cref="OverlayWindow"/>. It grows out of the ground when she sets it up and shrinks away when
/// she packs it; tweens only, nothing runs in between.
/// </summary>
public partial class TargetWindow : OverlayWindow
{
    // spots in the picture (art px). As drawn the face looks right, to an archer on that side.
    static readonly Vector2 Gold = new(16.5f, 25.5f), Post = new(12.5f, 88f);
    /// <summary>Half the painted face's width and height (art px): beyond it is the bare rope rim, <see cref="Rim"/> times as far.</summary>
    static readonly Vector2 Face = new(6.5f, 18f);
    public const float Rim = 1.2f;
    const int Margin = 44, Buried = 8;             // room for the arrows round the picture; how much of an arrow is inside the rope

    readonly Painter _painter = new() { TextureFilter = CanvasItem.TextureFilterEnum.Nearest, Visible = false };
    readonly List<(Vector2 At, float Angle, Texture2D Picture)> _arrows = new();
    Tween? _tween, _shake;
    Texture2D? _picture;
    Vector2 _foot;                                 // where the post stands (desktop px)
    bool _right;                                   // the face looks right
    float _size, _nudge;

    static float Art => BodySprite.ArtScale;

    /// <summary>True from <see cref="Place"/> until it is packed away.</summary>
    public bool Standing { get; private set; }
    public int Arrows => _arrows.Count;
    public event Action? Revealed;

    /// <summary>How far it reaches to either side of its post (desktop px).</summary>
    public static float HalfWidth => 16f * Art;

    public TargetWindow() => AddChild(_painter);

    Vector2 Spot(Vector2 picture) => _foot + new Vector2((picture.X - Post.X) * (_right ? 1 : -1), picture.Y - Post.Y) * Art;

    /// <summary>The middle of the gold (desktop px).</summary>
    public Vector2 Bull => Spot(Gold);

    /// <summary>A place on the face: (0, 0) = the middle, length 1 = the edge of the paint.</summary>
    public Vector2 OnFace(Vector2 at) => Bull + at * Face * Art;

    /// <summary>Where the gold is for a target whose post stands at <paramref name="foot"/>.</summary>
    public static Vector2 BullAt(Vector2 foot, bool facesRight) => foot + new Vector2((Gold.X - Post.X) * (facesRight ? 1 : -1), Gold.Y - Post.Y) * Art;

    /// <summary>Sets it up with its post at <paramref name="foot"/> (desktop px), the face toward her. False without its picture.</summary>
    public bool Place(Vector2 foot, bool facesRight)
    {
        _picture ??= BodySprite.Part("target_00.png");
        if (_picture == null) return false;
        var generation = Restart();
        _tween?.Kill();
        _shake?.Kill();
        (_foot, _right, _size, _nudge) = (foot, facesRight, 0, 0);
        _arrows.Clear();
        Standing = true;
        Hold();
        _painter.Visible = false;
        var half = (Post.X + Margin) * Art;
        var tall = (Post.Y + 6) * Art;
        var box = Fit(new Rect2I((int)(foot.X - half), (int)(foot.Y - tall), (int)(half * 2), (int)(tall + 2 * Art)));
        Position = box.Position;
        Size = box.Size;
        _painter.Owner_ = this;
        Reveal(generation);
        return true;
    }

    async void Reveal(int generation)
    {
        if (!await Settle(generation)) return;
        _painter.Visible = true;
        var s = (Vector2)Size;                                       // (all of it is empty round the target, and clicks go through)
        DisplayServer.WindowSetMousePassthrough(new[] { Vector2.Zero, new Vector2(s.X, 0), s, new Vector2(0, s.Y) }, GetWindowId());
        Revealed?.Invoke();
        Grow(1f, 0.3, Tween.TransitionType.Back, null);
    }

    void Grow(float to, double seconds, Tween.TransitionType how, Action? then)
    {
        _tween?.Kill();
        _tween = CreateTween();
        _tween.TweenMethod(Callable.From<float>(f => { _size = f; _painter.QueueRedraw(); }), _size, to, seconds)
            .SetTrans(how).SetEase(to > 0 ? Tween.EaseType.Out : Tween.EaseType.In);
        if (then != null) _tween.TweenCallback(Callable.From(then));
    }

    /// <summary>An arrow has gone in at <paramref name="at"/> (desktop px), flying along <paramref name="dir"/>: it stays there.</summary>
    public void Stick(Vector2 at, Vector2 dir, Texture2D arrow)
    {
        if (!Standing) return;
        _arrows.Add((at, dir.Angle(), arrow));
        Shake();
    }

    /// <summary>It is knocked back a pixel and settles.</summary>
    public void Shake()
    {
        if (!Standing) return;
        _shake?.Kill();
        _shake = CreateTween();
        foreach (var to in new[] { -1f, 1f, -1f, 0f })
        {
            _shake.TweenCallback(Callable.From(() => { _nudge = (_right ? to : -to) * Art; _painter.QueueRedraw(); }));
            _shake.TweenInterval(0.05);
        }
    }

    /// <summary>She packs it up: it shrinks into the ground and is gone, arrows and all.</summary>
    public void Pack()
    {
        if (Standing) Grow(0f, 0.25, Tween.TransitionType.Back, End);
    }

    /// <summary>Gone at once.</summary>
    public void End()
    {
        if (!Standing) return;
        Standing = false;
        Cancel();
        _tween?.Kill();
        _shake?.Kill();
        _arrows.Clear();
        Hold();
        _painter.Visible = false;
        Size = IdleSize;
    }

    sealed partial class Painter : Node2D
    {
        public TargetWindow? Owner_;

        public override void _Draw()
        {
            if (Owner_ is not { Standing: true, _picture: { } picture } w || w._size <= 0.01f) return;
            var foot = w._foot - (Vector2)w.Position + new Vector2(w._nudge, 0);
            var k = w._size * Art;
            DrawSetTransform(foot, 0, new Vector2(w._right ? k : -k, k));
            DrawTexture(picture, -Post);
            foreach (var (at, angle, arrow) in w._arrows)
            {
                var size = arrow.GetSize() - new Vector2(Buried, 0);
                DrawSetTransform(foot + (at - w._foot) * w._size, angle, new Vector2(k, k));
                DrawTextureRectRegion(arrow, new Rect2(-size.X, -size.Y / 2, size), new Rect2(Vector2.Zero, size));
            }
        }
    }
}
