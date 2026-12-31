using System;
using System.Collections.Generic;
using Godot;

namespace Lily.Body;

// A shield she holds in the way of something (over her head, beside what she wants to keep) or rides on (Body/BodyController.Cover.cs,
// Body/BodyController.Sled.cs): one picture in her own window, in front of her. The window's region grows by it as by a find.
public partial class BodySprite
{
    Sprite2D? _cover;
    Vector2 _coverAt, _coverKnock;

    public bool CoverShowing => _cover is { Visible: true };
    /// <summary>The shield's box, window px (for the self-test: none of it may be outside the window).</summary>
    public Rect2 CoverBox => _cover?.Texture is not { } t ? default : new Rect2(_coverAt - t.GetSize() * PixelScale / 2f, t.GetSize() * PixelScale);

    /// <summary>The shield with its middle at <paramref name="at"/> (window px).</summary>
    public void ShowCover(Texture2D picture, Vector2 at, bool flipX = false, bool flipY = false)
    {
        if (_cover == null)
        {
            _cover = new Sprite2D { Centered = true, TextureFilter = TextureFilterEnum.Nearest, ZIndex = 5 };
            AddChild(_cover);
        }
        (_cover.Texture, _cover.FlipH, _cover.FlipV, _cover.Visible) = (picture, flipX, flipY, true);
        _coverKnock = Vector2.Zero;
        MoveCover(at);
        var box = CoverBox.Grow(6 * PixelScale);
        var (min, max) = (box.Position, box.End);
        if (_findRegion.Length > 0) { min = min.Min(_findRegion[0]); max = max.Max(_findRegion[2]); }
        min = min.Max(Vector2.Zero);
        max = max.Min(WindowSize);
        _findRegion = new[] { min, new Vector2(max.X, min.Y), max, new Vector2(min.X, max.Y) };
        ApplyHitboxAfterDraw();
    }

    public void MoveCover(Vector2 at, float scale = 1f)
    {
        if (_cover == null) return;
        _coverAt = at;
        _cover.Position = (at + _coverKnock).Round();
        _cover.Scale = Vector2.One * (PixelScale * scale);
    }

    /// <summary>Something hit it: pushed so far (window px) out of its place.</summary>
    public void KnockCover(Vector2 push)
    {
        _coverKnock = push;
        MoveCover(_coverAt);
    }

    public void HideCover()
    {
        if (_cover is not { Visible: true }) return;
        _cover.Visible = false;
        if (!_find.Visible) _findRegion = Array.Empty<Vector2>();
        if (!_regionDeferred) ApplyHitbox();
    }
}
