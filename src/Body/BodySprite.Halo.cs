using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// The halo she can wish for: one small picture kept over the top of her head, found from the frame's own pixels, so it
// needs no drawing per pose or outfit. Hidden where her hands are above her head or she is turned about.
public partial class BodySprite
{
    Sprite2D? _ring;
    bool _ringWorn;
    readonly Dictionary<Texture2D, Vector2> _ringAt = new();       // frame px: the middle of her head's top
    static readonly string[] NoRing = { "grab", "fall", "carried", "present", "nap", "dive" };

    public bool HaloShowing => _ring is { Visible: true };

    public void SetHalo(bool on)
    {
        _ringWorn = on;
        if (on && _ring == null)
        {
            _ring = new Sprite2D { Texture = GD.Load<Texture2D>("res://assets/ui/halo.png"), TextureFilter = TextureFilterEnum.Nearest, ZIndex = 5 };
            AddChild(_ring);
            _sprite.FrameChanged += PlaceHalo;
            _sprite.AnimationChanged += PlaceHalo;
        }
        PlaceHalo();
        if (!_regionDeferred) ApplyHitbox();
    }

    void PlaceHalo()
    {
        if (_ring == null) return;
        var name = _sprite.Animation.ToString();
        var shown = _ringWorn && !Tumbling && !Rolling && !Array.Exists(NoRing, name.StartsWith);
        var picture = shown ? _sprite.SpriteFrames.GetFrameTexture(name, _sprite.Frame) : null;
        _ring.Visible = picture != null;
        if (picture == null) return;
        if (!_ringAt.TryGetValue(picture, out var top)) _ringAt[picture] = top = HeadTop(picture);
        var x = _sprite.FlipH ? picture.GetWidth() - top.X : top.X;
        _ring.Scale = _sprite.Scale;
        _ring.Position = _sprite.Position + new Vector2(x, top.Y - 3) * _sprite.Scale;
    }

    static Vector2 HeadTop(Texture2D picture)
    {
        var image = picture.GetImage();
        if (image.IsCompressed()) image.Decompress();
        int top = -1, left = image.GetWidth(), right = 0;
        for (var y = 0; y < image.GetHeight() && (top < 0 || y < top + 12); y++)
            for (var x = 0; x < image.GetWidth(); x++)
            {
                if (image.GetPixel(x, y).A < 0.5f) continue;
                if (top < 0) top = y;
                left = Math.Min(left, x);
                right = Math.Max(right, x);
            }
        return top < 0 ? Vector2.Zero : new Vector2((left + right + 1) / 2f, top);
    }

    /// <summary>The halo's box in window pixels, with room for a step's bob; empty while it is not showing.</summary>
    Vector2[] HaloCorners()
    {
        if (_ring is not { Visible: true }) return Array.Empty<Vector2>();
        var half = _ring.Texture.GetSize() * _ring.Scale / 2f + new Vector2(6, 10);
        Vector2 min = (_ring.Position - half).Clamp(Vector2.Zero, WindowSize), max = (_ring.Position + half).Clamp(Vector2.Zero, WindowSize);
        return new[] { min, new Vector2(max.X, min.Y), max, new Vector2(min.X, max.Y) };
    }
}
